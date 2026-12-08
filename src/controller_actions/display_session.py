"""Start/stop/resume the native X11 display sessions."""

from __future__ import annotations

import logging

from core.constants import PREF_DISPLAY_SETTINGS
from core.state import DEFAULT_DISPLAY_SETTINGS, state
from services import desk_service
from services.desk_service import x11_prefs, x11_runtime

from ._common import _reason

logger = logging.getLogger(__name__)


class DisplaySessionMixin:
    async def open_display(self, container: str) -> None:
        """Card/tab entry point: ALWAYS opens the launch sheet. A running
        display is listed under Running on the tab (the user can resume it
        there); this entry point never silently resumes one — multi-display
        and kill reliability depend on the sheet being the only start path."""
        state.display_error = ""
        await self.probe_display(container)
        caps = self._display_caps(container)
        from screens.display_launcher import show_display_sheet

        show_display_sheet(self.page, self.methods, container, caps)

    async def start_display(
        self,
        container: str,
        app_command: str | None = None,
        display: int | None = None,
        options: dict | None = None,
        bare: bool = False,
    ) -> None:
        """Start one native display session (key `container:display`).

        `app_command` is the command that runs on the display (a desktop
        starter such as startxfce4 is just another command). `options` carries
        the advanced login options (user, work_dir, env, bind, shared_tmp,
        shared_home, isolated, fix_low_ports) — everything proot-distro's login
        supports. The X server is Xlorie; the display is the native Activity.
        `bare=True` starts the X server only (the terminal hand-off); no guest
        command and no native window until the user opens it from the tab.
        """
        manager = self.desk_manager
        if any(
            s.status.value == "starting"
            for s in manager.running() + manager.for_container(container)
        ) or any(
            s.status is desk_service.DeskStatus.STARTING for s in manager.for_container(container)
        ):
            self.show_snack("a display is already starting. Wait a moment")
            return
        await self.ad_service.show_interstitial()
        settings = self._display_settings()
        state.display_error = ""
        state.display_status = "starting"
        state.display_status_text = f"starting the X11 display in {container}…"
        self.show_snack(state.display_status_text)
        try:
            session = await manager.start(
                container,
                display=display,
                app_command=app_command,
                bare=bare,
                options=options,
                mic=False,  # mic off at start; the grant/toggle happens after
                guest_notifications=bool(settings.get("forward_guest_notifications", True)),
                audio_latency_ms=int(settings.get("audio_latency_ms", 0) or 0),
                audio_pm=int(settings.get("audio_pm", 2) or 2),
                audio_rate=int(settings.get("audio_rate", 0) or 0),
                audio_no_close_hack=bool(settings.get("audio_no_close_hack", False)),
                mic_rate=int(settings.get("mic_rate", 0) or 0),
                mic_format=str(settings.get("mic_format", "") or ""),
                mic_channels=int(settings.get("mic_channels", 0) or 0),
                resample_method=str(settings.get("resample_method", "") or ""),
            )
        except Exception as exc:
            if state.display_status == "starting":
                state.display_status = "error"
                state.display_error = _reason(exc)
                self.show_snack(f"display failed: {state.display_error}")
            from core import shared_services

            self.page.run_task(
                shared_services.announce, f"display failed in {container}", self.page
            )
            logger.exception("display start failed for %s", container)
            return
        state.active_display = session.key
        state.display_status = "running"
        state.display_status_text = f"X11 on :{session.display} ({session.mode})"
        state.display_error = ""
        # Persist the settings that produced this session (prefs service).
        prefs = getattr(self, "prefs", None)
        if prefs is not None:
            try:
                import json

                await prefs.set(PREF_DISPLAY_SETTINGS, json.dumps(self._display_settings()))
            except Exception as exc:
                logger.debug("display_settings persist failed: %s", exc)
        await self._update_fgs()

    async def set_display_mic(self, key: str, enabled: bool) -> None:
        """Toggle the mic at runtime for a running display. Turning ON requests
        RECORD_AUDIO first; the daemon only loads the mic module after the
        grant, and a denial leaves the mic off instead of claiming it is on."""
        manager = getattr(self, "desk_manager", None)
        if manager is None:
            return
        if enabled:
            granted = await self._ensure_mic_permission()
            if not granted:
                self.show_snack("microphone permission denied. Allow it to use the mic")
                return
            await manager.set_mic(key, True)
            session = manager.get(key)
            alive = manager.pulse_server_alive()
            if session is not None and session.mic and alive:
                self.show_snack("microphone on")
            else:
                self.show_snack("microphone could not start. Check the display logs")
            await self._update_fgs(force=True)
            return
        await manager.set_mic(key, False)
        self.show_snack("microphone off")
        await self._update_fgs(force=True)

    async def stop_display(self, key: str) -> None:
        await self.ad_service.show_interstitial()
        await self.desk_manager.stop(key)
        if state.active_display == key:
            state.active_display = None
            state.display_status = "idle"
            state.display_status_text = ""
        await self._update_fgs()

    async def retry_display(self, key: str) -> None:
        """Retry a failed display with the SAME shape it had (command, login
        options, display number) — a bare start_display call would lose them."""
        session = self.desk_manager.get(key)
        if session is None:
            self.show_snack("that display is gone")
            return
        await self.start_display(
            session.container,
            app_command=session.app_command or None,
            display=session.display,
            options=dict(getattr(session, "login_options", None) or {}),
            bare=session.mode == "display",
        )

    async def resume_display(self, key: str) -> None:
        """Re-enter a running display (Running-row Open / card tap): open the
        native X11 Activity for its tag."""
        session = self.desk_manager.get(key)
        if session is None or session.status is not desk_service.DeskStatus.RUNNING:
            self.show_snack("that display is not running")
            return
        try:
            x11_prefs.ensure_defaults()
            x11_runtime.start_activity(session.tag)
        except Exception as exc:
            self.show_snack(f"could not open the native display: {_reason(exc)}")
            return
        state.active_display = key

    async def open_display_settings(self, _key: str | None = None) -> None:
        """Our full display-options screen: every Termux:X11 preference plus
        the app-owned switches, with changes applied through the :x11 receiver."""
        from screens.display_settings import show_display_settings

        show_display_settings(self.page, self.methods)

    async def open_x11_settings(self, _key: str | None = None) -> None:
        """Open Termux:X11's own preferences (resolution/scaling, touch mode,
        extra keys, clipboard, keyboard, PiP). Exported by the AAR."""
        try:
            x11_runtime.open_preferences()
        except Exception as exc:
            self.show_snack(f"could not open X11 settings: {_reason(exc)}")

    # ── settings ──────────────────────────────────────────────────────────────

    def _display_settings(self) -> dict:
        return {**DEFAULT_DISPLAY_SETTINGS, **(state.display_settings or {})}

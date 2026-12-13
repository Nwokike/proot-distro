"""Start/stop/resume the native X11 display sessions."""

from __future__ import annotations

import asyncio
import logging

from core.constants import PREF_DISPLAY_SETTINGS
from core.state import DEFAULT_DISPLAY_SETTINGS, state
from services import desk_service, desktop_catalog, install_jobs, user_service
from services.desk_service import x11_options, x11_prefs, x11_runtime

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

    async def open_desktop(self, container: str, recipe_id: str | None = None) -> None:
        """Home primary action: open the installed desktop, or offer to install one."""
        await self.probe_display(container)
        if recipe_id:
            user = next(
                (item for item in self.user_desktop_recipes() if str(item.get("id")) == recipe_id),
                None,
            )
            chosen = desktop_catalog.BY_ID.get(recipe_id) or (
                desktop_catalog.from_user(user) if user else None
            )
            if chosen is not None:
                await self._select_desktop(container, chosen.id)
        recipe = self.desktop_recipe(container)
        if recipe is None:
            await self.open_desktop_install(container)
            return
        starter = recipe.start_command or "startxfce4"
        # Resume only the desktop itself. A bare X display or another app's
        # individual display must not stand in for the desktop.
        existing = [
            session
            for session in self.desk_manager.running()
            if session.container == container
            and session.mode != "display"
            and session.app_command == starter
        ]
        if existing:
            await self.resume_display(existing[-1].key)
            return
        await self.start_display(container, app_command=starter, desktop=True)

    async def open_desktop_install(self, container: str) -> None:
        await self.probe_display(container)
        from components.desktop_install import show_desktop_install_sheet

        show_desktop_install_sheet(
            self.page, self.methods, container, self._display_caps(container)
        )

    async def install_desktop(
        self,
        container: str,
        desktop_env: str = "xfce",
        edited_script: str | None = None,
        replace_job_id: str | None = None,
    ) -> None:
        """Install a built-in or user desktop, select it, then re-probe."""
        if not state.online:
            self.show_snack("offline: package downloads may fail; cached packages still work")
        busy = getattr(self, "_desktop_installs", None)
        if busy is None:
            busy = set()
            self._desktop_installs = busy
        store_busy = any(
            job.kind == "desktop" and job.target == container for job in self.install_jobs.active()
        )
        if container in busy or store_busy:
            self.show_snack(f"a desktop is already installing in {container}")
            return
        busy.add(container)
        builtin = desktop_catalog.BY_ID.get(desktop_env)
        user = next(
            (item for item in self.user_desktop_recipes() if str(item.get("id")) == desktop_env),
            None,
        )
        recipe = builtin or (desktop_catalog.from_user(user) if user else None)
        if recipe is not None and recipe.install_mode == "register":
            busy.discard(container)
            await self.register_desktop(container, user or {})
            return
        if recipe is None and not (edited_script and edited_script.strip()):
            busy.discard(container)
            self.show_snack(f"unknown desktop {desktop_env}")
            return
        if edited_script is None and user is not None:
            edited_script = str(user.get("install_script") or "").strip() or None
        caps = self._display_caps(container)
        if not caps:
            await self.probe_display(container, force=True)
            caps = self._display_caps(container)
        label = recipe.label if recipe is not None else desktop_env
        job = self.install_jobs.start(
            kind="desktop",
            target=container,
            title=f"{label} in {container}",
            metadata={
                "container": container,
                "desktop_env": desktop_env,
                "edited_script": edited_script,
            },
        )
        if replace_job_id and replace_job_id != job.id:
            # Retry: the old record/log is replaceable only now that the new
            # job exists. An early return above must keep the failure evidence.
            self.install_jobs.dismiss(replace_job_id)
        from components.install_jobs_ui import show_job_dialog

        try:
            show_job_dialog(self.page, self.install_jobs, job.id, self.methods)
        except Exception as exc:
            logger.debug("desktop install progress unavailable: %s", exc)
        self.show_snack(f"installing {label} in {container}…")
        self._wakelock(True)

        def _on_start(session) -> None:
            job.cancel = session.stop
            if job.metadata.get("cancelled"):
                # Stop was tapped before the PTY existed: honor it now.
                session.stop()

        def _on_done(result: dict | None) -> None:
            # Runs on the install worker thread. The page coroutine can be
            # cancelled or destroyed while the install continues; this keeps
            # the job terminal instead of stuck RUNNING forever.
            if job.metadata.get("cancelled"):
                self.install_jobs.finish_if_active(
                    job, install_jobs.JobStatus.CANCELLED, stage="Install stopped."
                )
                return
            if result is None:
                self.install_jobs.finish_if_active(
                    job,
                    install_jobs.JobStatus.FAILED,
                    stage="Install failed before it could run; the log is preserved.",
                )
                return
            if result.get("ok"):
                self.install_jobs.finish_if_active(
                    job,
                    install_jobs.JobStatus.SUCCESS,
                    stage=f"{label} is installed.",
                    returncode=result.get("returncode"),
                )
                return
            conflict = desk_service.lock_conflict(str(result.get("output") or ""))
            self.install_jobs.finish_if_active(
                job,
                install_jobs.JobStatus.FAILED,
                stage=conflict or f"Install failed (exit {result.get('returncode')})",
                returncode=result.get("returncode"),
            )

        def _on_worker() -> None:
            # The worker thread is alive; from here the install must be allowed
            # to finish even if the page coroutine that awaits it disappears.
            job.metadata["worker_started"] = True

        await self._update_fgs(force=True)
        try:
            result = await desk_service.install_desktop(
                container,
                caps,
                desktop_env,
                on_chunk=lambda data: self.install_jobs.feed(job, data),
                on_start=_on_start,
                on_worker=_on_worker,
                on_done=_on_done,
                edited_script=edited_script,
            )
        except asyncio.CancelledError:
            # The page/session went away mid-install. If the worker started, it
            # owns the terminal state and the install keeps running (background
            # installs are a feature). Only a cancellation before the worker
            # could start leaves no finisher.
            if not job.metadata.get("worker_started"):
                self.install_jobs.finish_if_active(
                    job,
                    install_jobs.JobStatus.FAILED,
                    stage="Install stopped before it started.",
                )
            busy.discard(container)
            # Do not leave the wakelock/FGS pinned to a cancelled task. If the
            # worker started, the job is still active and these stay on; if it
            # never started, they turn off now.
            self._restore_wakelock()
            try:
                self.page.run_task(self._update_fgs, True)
            except RuntimeError:
                pass
            raise
        except Exception as exc:
            self.install_jobs.finish(
                job,
                install_jobs.JobStatus.FAILED,
                stage=f"Install failed: {_reason(exc)}",
            )
            self.show_snack(f"desktop install failed: {_reason(exc)}")
            logger.exception("desktop install failed for %s", container)
            await self._update_fgs(force=True)
            self._restore_wakelock()
            return
        finally:
            busy.discard(container)
        cancelled = bool(job.metadata.get("cancelled"))
        if not result.get("ok"):
            conflict = (
                None if cancelled else desk_service.lock_conflict(str(result.get("output") or ""))
            )
            stage = (
                "Install stopped."
                if cancelled
                else conflict or f"Install failed (exit {result.get('returncode')})"
            )
            self.install_jobs.finish(
                job,
                install_jobs.JobStatus.CANCELLED if cancelled else install_jobs.JobStatus.FAILED,
                stage=stage,
                returncode=result.get("returncode"),
            )
            if cancelled:
                self.show_snack("desktop install stopped")
            elif conflict:
                logger.warning("desktop install lock conflict in %s", container)
                self.show_snack(conflict)
            else:
                self.show_snack(
                    f"desktop install failed (exit {result.get('returncode')}); "
                    "check the display logs"
                )
            await self._update_fgs(force=True)
            self._restore_wakelock()
            return
        from core import probe_cache

        await self._select_desktop(container, desktop_env)
        probe_cache.drop("caps", container)
        state.display_support = {
            key: value for key, value in (state.display_support or {}).items() if key != container
        }
        await self.probe_display(container, force=True)
        # Refresh apps now so new .desktop icons appear without the cache wait.
        await self.probe_apps(container, force=True)
        caps_after = self._display_caps(container)
        if caps_after.get("error"):
            message = f"Packages installed, but the container check failed: {caps_after['error']}"
        elif not caps_after.get("has_desktop"):
            message = (
                f"{label} packages were installed, but no desktop starter was found. "
                "Check the script or register the start command manually."
            )
        else:
            message = ""
        if message:
            self.install_jobs.finish(job, install_jobs.JobStatus.FAILED, stage=message)
            self.show_snack(message)
            await self._update_fgs(force=True)
            self._restore_wakelock()
            return
        self.install_jobs.finish(
            job,
            install_jobs.JobStatus.SUCCESS,
            stage=f"{label} is installed.",
            returncode=result.get("returncode"),
        )
        self.show_snack(f"{label} installed in {container}")
        await self._update_fgs(force=True)
        self._restore_wakelock()

    async def start_display(
        self,
        container: str,
        app_command: str | None = None,
        display: int | None = None,
        options: dict | None = None,
        bare: bool = False,
        desktop: bool = False,
        fill_screen: bool | None = None,
    ) -> desk_service.DeskSession | None:
        """Start one native display session (key `container:display`).

        `app_command` is the command that runs on the display (a desktop
        starter such as startxfce4 is just another command). `options` carries
        the advanced login options (user, work_dir, env, bind, shared_tmp,
        shared_home, isolated, fix_low_ports) — everything proot-distro's login
        supports. The X server is Xlorie; the display is the native Activity.
        `bare=True` starts the X server only (the terminal hand-off); no guest
        command and no native window until the user opens it from the tab.
        """
        if getattr(self, "_shutting_down", False):
            return None
        manager = self.desk_manager
        if any(
            s.status.value == "starting"
            for s in manager.running() + manager.for_container(container)
        ) or any(
            s.status is desk_service.DeskStatus.STARTING for s in manager.for_container(container)
        ):
            self.show_snack("a display is already starting. Wait a moment")
            return None
        await self.ad_service.show_interstitial()
        settings = self._display_settings()
        fill = bool(settings.get("fill_screen", True)) if fill_screen is None else fill_screen
        mic = bool(settings.get("mic", True))
        if mic and not await self._ensure_mic_permission():
            mic = False
            self.show_snack("microphone permission not granted; starting without the mic")
        state.display_error = ""
        state.display_status = "starting"
        state.display_status_text = f"starting the X11 display in {container}…"
        self.show_snack(state.display_status_text)
        runtime_options = dict(options or {})
        runtime_options.setdefault("user", user_service.resolve_user(container))
        shell_problem = await user_service.apply_shell_option(container, runtime_options)
        if shell_problem:
            self.show_snack(shell_problem)
            return None
        try:
            session = await manager.start(
                container,
                display=display,
                app_command=app_command,
                bare=bare,
                desktop=desktop,
                fill_screen=fill,
                options=runtime_options,
                mic=mic,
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
            return None
        if session.status is not desk_service.DeskStatus.RUNNING:
            # Cancelled or already ended while starting: never claim a running
            # display (the manager already tore the half-started tree down).
            state.active_display = None
            state.display_status = "idle"
            state.display_status_text = ""
            return session
        state.active_display = session.key
        state.display_status = "running"
        state.display_status_text = f"Display :{session.display} running"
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
        return session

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
            ok = await manager.set_mic(key, True)
            session = manager.get(key)
            alive = manager.pulse_server_alive()
            if ok and session is not None and session.mic and alive:
                self.show_snack("microphone on")
            else:
                self.show_snack("microphone could not start. Check the display logs")
            await self._update_fgs(force=True)
            return
        ok = await manager.set_mic(key, False)
        self.show_snack(
            "microphone off" if ok else "microphone could not stop. Check the display logs"
        )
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
            desktop=session.desktop,
            fill_screen=session.fill_screen,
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
            # A previous window close only detached; clear its marker so the
            # recreated Activity is not mistaken for a fresh close.
            x11_runtime.consume_closed_marker(session.tag)
            x11_runtime.start_activity(session.tag)
        except Exception as exc:
            self.show_snack(f"could not open the native display: {_reason(exc)}")
            return
        state.active_display = key

    async def estimate_desktop_size(self, container: str, desktop_env: str) -> dict | None:
        caps = self._display_caps(container)
        if not caps:
            await self.probe_display(container, force=True)
            caps = self._display_caps(container)
        return await desk_service.estimate_desktop_size(container, caps, desktop_env)

    async def toggle_display_option(self, key: str) -> None:
        """Toggle one native Termux:X11 boolean option on the live display."""
        option = x11_options.BY_KEY.get(key)
        if option is None or option.kind != "bool":
            return
        try:
            values = await asyncio.to_thread(x11_prefs.read_all)
            new_value = not bool(values.get(key))
            ok = await asyncio.to_thread(x11_prefs.apply, {key: new_value})
        except Exception as exc:
            self.show_snack(f"could not change {option.label.lower()}: {_reason(exc)}")
            return
        if not ok:
            self.show_snack(f"could not change {option.label.lower()}")
            return
        self.show_snack(f"{option.label} {'on' if new_value else 'off'}")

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

"""Display session lifecycle: spawn, readiness, teardown."""

from __future__ import annotations

import asyncio
import logging
import threading

from . import x11_runtime
from .audio_mixin import AudioMixin
from .models import (
    MAX_DISPLAY_NUMBER,
    DeskSession,
    DeskStatus,
    session_key,
)
from .process_mixin import ProcessMixin
from .spawn_mixin import SpawnMixin

logger = logging.getLogger(__name__)


class DeskManager(SpawnMixin, AudioMixin, ProcessMixin):
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._sessions: dict[str, DeskSession] = {}
        # One PulseAudio daemon for the whole app (guest apps reach it over
        # loopback); started with the first display, stopped with the last.
        self._pulse_process = None
        self._pulse_lock = threading.RLock()
        self._pulse_config = None
        self.on_sessions_changed = None
        self.on_log_line = None
        self.on_guest_notification = None

    def _notify_changed(self) -> None:
        cb = self.on_sessions_changed
        if cb is not None:
            try:
                cb()
            except Exception:
                logger.debug("on_sessions_changed callback failed", exc_info=True)

    # ── public async API ──────────────────────────────────────────────────────

    async def start(
        self,
        container: str,
        *,
        display: int | None = None,
        app_command: str | None = None,
        keep_open: bool = False,
        bare: bool = False,
        desktop: bool = False,
        fill_screen: bool = True,
        options: dict | None = None,
        mic: bool = False,
        guest_notifications: bool = False,
        audio_latency_ms: int = 0,
        audio_pm: int = 2,
        audio_rate: int = 0,
        audio_no_close_hack: bool = False,
        mic_rate: int = 0,
        mic_format: str = "",
        mic_channels: int = 0,
        resample_method: str = "",
    ) -> DeskSession:
        options = dict(options or {})
        shared_tmp = bool(options.get("shared_tmp"))
        with self._lock:
            if display is None:
                display = self.next_free_display()
                if display < 0:
                    raise RuntimeError(f"no free X display number (0-{MAX_DISPLAY_NUMBER})")
            key = session_key(container, display)
            existing = self._sessions.get(key)
            if existing and existing.status in (DeskStatus.RUNNING, DeskStatus.STARTING):
                # An explicit number the user picked must never silently resume
                # another session (the sheet offers every number; the owner
                # ruling is that the sheet is the only start path).
                raise RuntimeError(
                    f"display :{display} is already {existing.status.value} — pick another number"
                )
            tag = x11_runtime.safe_tag(f"{container}-{display}")
            session = DeskSession(
                container=container,
                key=key,
                mode="display" if bare else "app",
                desktop=bool(desktop),
                fill_screen=bool(fill_screen),
                app_command=(app_command or "").strip(),
                keep_open=bool(keep_open),
                display=display,
                tag=tag,
                tmpdir=str(x11_runtime.guest_tmp_dir(container, shared_tmp=shared_tmp)),
                shared_tmp=shared_tmp,
                mic=mic,
                guest_notifications=bool(guest_notifications),
                audio_latency_ms=audio_latency_ms,
                audio_pm=audio_pm,
                audio_rate=audio_rate,
                audio_no_close_hack=audio_no_close_hack,
                mic_rate=mic_rate,
                mic_format=mic_format,
                mic_channels=mic_channels,
                resample_method=resample_method,
                login_options=options,
            )
            session.status = DeskStatus.STARTING
            self._sessions[key] = session
        self._notify_changed()
        session._loop = asyncio.get_running_loop()
        try:
            await asyncio.to_thread(self.spawn_guarded, session)
        except Exception as exc:
            if session._cancel.is_set():
                # The user cancelled the start (Stop flipped the event and will
                # finish the teardown): not an error, never a Failed row.
                return session
            with self._lock:
                session.status = DeskStatus.ERROR
                session.error = str(exc).strip().splitlines()[0][:200] or exc.__class__.__name__
            self._notify_changed()
            raise
        if session.status is DeskStatus.STOPPING:
            return session
        if session.status is DeskStatus.ERROR:
            self._kill_session(session)
            raise RuntimeError(session.error or "the display failed to start")
        if session.status is not DeskStatus.STARTING:
            return session
        session.status = DeskStatus.RUNNING
        session.error = ""
        self._notify_changed()
        logger.info(
            "display: %s ready on :%d (Xlorie + native Activity)", session.key, session.display
        )
        return session

    async def stop(self, key: str) -> None:
        with self._lock:
            session = self._sessions.get(key)
            if session is None or session.status is DeskStatus.IDLE:
                return
            # Flip the cancel event FIRST: an in-flight spawn checks it between
            # every stage, so a cancelled start can never continue into the
            # guest/Activity stages while the teardown runs.
            session._cancel.set()
            session.status = DeskStatus.STOPPING
        self._notify_changed()
        try:
            x11_runtime.stop_activity(session.tag)
        except Exception:
            pass
        await asyncio.to_thread(self._join_spawn_and_stop, session)
        self._maybe_stop_pulseaudio()
        self._notify_changed()

    def _join_spawn_and_stop(self, session: DeskSession) -> None:
        """Worker: wait for an in-flight spawn to notice the cancel (bounded),
        then tear the process groups down. Runs on a thread — join blocks."""
        spawn_thread = session._spawn_thread
        if spawn_thread is not None and spawn_thread is not threading.current_thread():
            spawn_thread.join(timeout=10.0)
        self._stop_sync(session)

    def _live_sessions(self) -> list[DeskSession]:
        """Displays that keep the app-wide PulseAudio daemon alive. ERROR rows
        are dead ends (Retry restarts them), not audio clients."""
        with self._lock:
            return [
                s
                for s in self._sessions.values()
                if s.status in (DeskStatus.RUNNING, DeskStatus.STARTING)
            ]

    def _maybe_stop_pulseaudio(self) -> None:
        """Stop the daemon when the last live display is gone. Called from both
        the async stop and the reader-thread self-exit path (safe: the daemon
        stop only needs the pulse lock, not the UI loop)."""
        if not self._live_sessions():
            self._stop_pulseaudio()

    async def stop_all(self) -> None:
        with self._lock:
            keys = [k for k, s in self._sessions.items() if s.status is not DeskStatus.IDLE]
        for key in keys:
            await self.stop(key)

    def shutdown_sync(self) -> None:
        """Bounded atexit teardown; no event loop required."""
        with self._lock:
            sessions = [s for s in self._sessions.values() if s.status is not DeskStatus.IDLE]
        for session in sessions:
            session._cancel.set()
            session.status = DeskStatus.STOPPING
            try:
                x11_runtime.stop_activity(session.tag)
            except Exception:
                pass
            self._stop_sync(session)
        self._stop_pulseaudio()

    async def set_mic(self, key: str, enabled: bool) -> bool:
        """Toggle the mic module at runtime; audio output is unaffected.

        A failed reconfiguration restores both the session flag and the
        previous daemon shape, so the UI/notification never claims mic-on
        while the daemon is down."""
        with self._lock:
            session = self._sessions.get(key)
            if session is None or session.status is not DeskStatus.RUNNING:
                return False
            previous = session.mic
            session.mic = enabled
        args = {
            "latency_ms": session.audio_latency_ms,
            "pm": session.audio_pm,
            "rate": session.audio_rate,
            "no_close_hack": session.audio_no_close_hack,
            "mic_rate": session.mic_rate,
            "mic_format": session.mic_format,
            "mic_channels": session.mic_channels,
            "resample_method": session.resample_method,
        }
        ok = await asyncio.to_thread(self._ensure_pulseaudio, mic=enabled, **args)
        if not ok:
            with self._lock:
                session.mic = previous
            await asyncio.to_thread(self._ensure_pulseaudio, mic=previous, **args)
        self._notify_changed()
        return ok

    def get(self, key: str) -> DeskSession | None:
        with self._lock:
            return self._sessions.get(key)

    def next_free_display(self) -> int:
        with self._lock:
            used = {s.display for s in self._sessions.values() if s.status is not DeskStatus.IDLE}
            for n in range(MAX_DISPLAY_NUMBER + 1):
                if n not in used:
                    return n
        return -1

    def running(self) -> list[DeskSession]:
        with self._lock:
            return [s for s in self._sessions.values() if s.status is DeskStatus.RUNNING]

    def release_page_bindings(self) -> None:
        """No WebView references anymore; kept for the controller's warm-reopen
        contract (the FGS keeps the process alive across activity recreate)."""

    def visible(self) -> list[DeskSession]:
        with self._lock:
            return [
                s
                for s in self._sessions.values()
                if s.status in (DeskStatus.RUNNING, DeskStatus.STOPPING)
            ]

    def failed(self) -> list[DeskSession]:
        with self._lock:
            return [s for s in self._sessions.values() if s.status is DeskStatus.ERROR]

    def starting(self) -> list[DeskSession]:
        with self._lock:
            return [s for s in self._sessions.values() if s.status is DeskStatus.STARTING]

    def for_container(self, container: str) -> list[DeskSession]:
        with self._lock:
            return [s for s in self._sessions.values() if s.container == container]

    def pulse_server_alive(self) -> bool:
        process = self._pulse_process
        if process is None or process.poll() is not None:
            return False
        return x11_runtime.probe_pulseaudio()

    def guest_display_env(self, container: str) -> dict[str, str]:
        """DISPLAY/DBUS/PULSE_SERVER for a NEW shell on `container` while one of
        its displays runs. Deterministic pick: app-mode first, then the lowest
        display; only RUNNING sessions count. Empty when no display runs."""
        from .display_env import guest_display_env as _env

        with self._lock:
            candidates = [
                s
                for s in self._sessions.values()
                if s.container == container and s.status is DeskStatus.RUNNING
            ]
        if not candidates:
            return {}
        chosen = min(candidates, key=lambda s: (s.mode == "display", s.display))
        return _env(
            chosen.display,
            pulse=self.pulse_server_alive(),
            bus=chosen.mode != "display",
        )


_SHARED: DeskManager | None = None


def shared_manager() -> DeskManager:
    """Process-wide display registry. The foreground service keeps the PROCESS
    alive when the activity is destroyed, so a module-level singleton is what
    makes running displays survive an app reopen (same pattern as
    SessionManager.shared_manager)."""
    global _SHARED
    if _SHARED is None:
        _SHARED = DeskManager()
    return _SHARED

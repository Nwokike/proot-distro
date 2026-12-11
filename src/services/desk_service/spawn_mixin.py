"""Session spawn, log tailing and readiness."""

from __future__ import annotations

import logging
import subprocess
import threading
import time
from pathlib import Path

from core import storage_paths
from services import session_service

from . import x11_prefs, x11_runtime
from .models import (
    MAX_LOG_BYTES,
    X11_READY_TIMEOUT,
    DeskSession,
    DeskStatus,
    write_guest_script,
)
from .script import build_guest_script

logger = logging.getLogger(__name__)


class SpawnMixin:
    def spawn_guarded(self, session: DeskSession) -> None:
        """Record the worker thread on the session (Stop joins it), then spawn."""
        session._spawn_thread = threading.current_thread()
        try:
            self._spawn(session)
        finally:
            session._spawn_thread = None

    def _cancel_spawn(self, session: DeskSession) -> None:
        """A cancelled start: reap the half-started tree, leave no error."""
        self._stop_sync(session)

    def _spawn(self, session: DeskSession) -> None:
        """Start the X server, wait for its socket, then the guest + Activity.

        Runs on a worker thread (``asyncio.to_thread``). Every failure raises;
        the manager marks the session ERROR and tears the half-started tree
        down. The X server is app-side; the guest only runs the command.
        """
        tmpdir = Path(session.tmpdir)
        tmpdir.mkdir(parents=True, exist_ok=True)
        xkb = x11_runtime.ensure_xkb_dir()
        if xkb is None:
            raise RuntimeError("the xkb data is missing from the flet-x11 wheel")
        fonts = x11_runtime.ensure_font_dir()
        x11_runtime.ensure_ttf_dir()

        # Remove a stale socket/lock from a crashed run. The manager only calls
        # this for a display it just allocated, never for a live session.
        x11_runtime.clean_x11_files(tmpdir, session.display)

        log_path = storage_paths.data_root() / "display-logs" / f"{session.key}.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_file = open(log_path, "wb", buffering=0)  # noqa: SIM115 - closed in _stop_sync / on failure
        session._log_file = log_file

        try:
            extra: list[str] = ["-nolisten", "tcp"]
            if fonts is not None:
                extra.extend(["-fp", str(fonts)])
            env = x11_runtime.server_env(
                apk=x11_runtime.apk_path(),
                native_dir=x11_runtime.native_library_dir(),
                host=x11_runtime.host_package(),
                tmpdir=tmpdir,
                xkb_root=xkb,
            )
            argv = x11_runtime.server_argv(
                session.display, session.tag, host=x11_runtime.host_package(), extra_args=extra
            )
            logger.info(
                "display: starting %s (%s on :%d, tag %s), socket %s",
                session.key,
                session.mode,
                session.display,
                session.tag,
                x11_runtime.socket_path(tmpdir, session.display),
            )
            session._server_process = x11_runtime.start_server(argv, env)
            session._server_reader = threading.Thread(
                target=self._read_logs, args=(session, session._server_process, "x11"), daemon=True
            )
            session._server_reader.start()
            # Cancel-aware readiness poll: Stop() flips the cancel event and
            # joins this thread, so a cancelled start must never continue into
            # the guest/Activity stages (device lesson: the old Xvnc wait had
            # no cancellation point and Cancel orphaned the X server).
            deadline = time.monotonic() + X11_READY_TIMEOUT
            socket = x11_runtime.socket_path(tmpdir, session.display)
            while True:
                if session._cancel.is_set():
                    self._cancel_spawn(session)
                    return
                if socket.exists():
                    break
                if session._server_process.poll() is not None:
                    raise RuntimeError(
                        f"the X server exited (code {session._server_process.returncode}) "
                        f"before creating {socket}"
                    )
                if time.monotonic() > deadline:
                    raise RuntimeError(f"timed out waiting for the X socket {socket}")
                time.sleep(0.25)

            if session._cancel.is_set():
                self._cancel_spawn(session)
                return
            self._ensure_pulseaudio(
                mic=session.mic,
                latency_ms=session.audio_latency_ms,
                pm=session.audio_pm,
                rate=session.audio_rate,
                no_close_hack=session.audio_no_close_hack,
                mic_rate=session.mic_rate,
                mic_format=session.mic_format,
                mic_channels=session.mic_channels,
                resample_method=session.resample_method,
            )
            self._write_display_env_file(session)

            if session._cancel.is_set():
                self._cancel_spawn(session)
                return

            if session.mode == "display":
                # Bare X display (started from a terminal): no guest command and
                # no Activity; the shell gets DISPLAY injected and the Display
                # tab can open the native window later.
                session.pid = None
                return

            # Open the native window before the desktop command starts. The
            # Activity sizes Xlorie from its real window; the desktop then
            # initializes at the actual portrait/landscape size instead of the
            # server's initial default resolution.
            x11_runtime.consume_closed_marker(session.tag)
            x11_prefs.ensure_defaults()
            x11_runtime.start_activity(session.tag)
            # Closing the native window only detaches it: the X server, guest
            # apps and audio keep running. Stop/Exit is the only teardown.
            # Let the Activity measure its real window before the guest asks
            # Xlorie for a screen size; otherwise a desktop can start at the
            # server's initial landscape default and resize afterwards.
            time.sleep(0.5)
            if session._cancel.is_set():
                self._cancel_spawn(session)
                return

            script = build_guest_script(
                display=session.display,
                pulse=self.pulse_server_alive(),
                notifications=session.guest_notifications,
                single_app=not session.desktop and session.fill_screen,
                app_command=session.app_command or None,
            )
            guest_script = write_guest_script(
                session.container, script, session.display, shared_tmp=session.shared_tmp
            )
            login_opts = getattr(session, "login_options", None)
            if login_opts:
                env, argv = session_service.session_argv_with_options(
                    session.container, {"login_cmd": ["/bin/sh", guest_script], **login_opts}
                )
            else:
                env, argv = session_service.command_argv(
                    container=session.container, command=["/bin/sh", guest_script]
                )
            session._process = subprocess.Popen(  # noqa: S603 - our hardened login argv
                argv,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                close_fds=True,
                start_new_session=True,
            )
            session.pid = session._process.pid
            session._reader = threading.Thread(
                target=self._read_logs, args=(session, session._process, "guest"), daemon=True
            )
            session._reader.start()

            if session._cancel.is_set():
                self._cancel_spawn(session)
                return
            if session.guest_notifications and session._process is not None:
                threading.Thread(
                    target=self._watch_guest_notifications, args=(session,), daemon=True
                ).start()
        except Exception as exc:
            session.error = str(exc).strip().splitlines()[0][:200] or exc.__class__.__name__
            # Persist the final reason before the log handle is closed, so the
            # durable "Display logs" contains the failure that ended startup.
            with session._log_lock:
                log_file = session._log_file
                if log_file is not None:
                    try:
                        log_file.write(f"[error] {session.error}\n".encode())
                    except OSError:
                        pass
            self._stop_sync(session, final_status=DeskStatus.ERROR)
            try:
                x11_runtime.stop_activity(session.tag)
            except Exception:
                pass
            raise

    def _write_display_env_file(self, session: DeskSession) -> None:
        """Write ``<guest /tmp>/x11/env`` in sourceable form
        (`source /tmp/x11/env`). Same values as the shell overlay."""
        try:
            from .display_env import guest_display_env

            tmp = x11_runtime.guest_tmp_dir(session.container, shared_tmp=session.shared_tmp)
            # Per-display file: several displays of one container must not
            # overwrite each other's hand-off environment.
            target = tmp / "x11" / f"env-{session.display}"
            target.parent.mkdir(parents=True, exist_ok=True)
            lines = [
                f"export {key}={value}"
                for key, value in guest_display_env(
                    session.display,
                    pulse=self.pulse_server_alive(),
                    bus=session.mode != "display",
                ).items()
            ]
            target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        except OSError as exc:
            logger.debug("display env file not written: %r", exc)

    def _read_logs(self, session: DeskSession, process, kind: str) -> None:
        if process.stdout is None:
            return
        while True:
            line = process.stdout.readline()
            if not line:
                break  # EOF: the process closed its stdout (usually dead)
            text = line.decode("utf-8", "replace").rstrip()
            session.log_tail.append(f"[{kind}] {text}" if kind == "x11" else text)
            logger.info("display[%s][%s] %s", session.key, kind, text)
            now = time.monotonic()
            if now - session._log_notify_at >= 0.1:
                session._log_notify_at = now
                cb = self.on_log_line
                if cb is not None:
                    try:
                        cb()
                    except Exception:
                        pass
            with session._log_lock:
                log_file = session._log_file
                if log_file is not None:
                    try:
                        if log_file.tell() < MAX_LOG_BYTES:
                            log_file.write(line)
                        else:
                            current = Path(log_file.name)
                            log_file.close()
                            rotated = current.with_suffix(current.suffix + ".1")
                            try:
                                rotated.unlink(missing_ok=True)
                                current.replace(rotated)
                            except OSError:
                                pass
                            log_file = open(current, "wb", buffering=0)  # noqa: SIM115
                            session._log_file = log_file
                            log_file.write(line)
                    except (OSError, ValueError):
                        pass
        cb = self.on_log_line
        if cb is not None:
            try:
                cb()
            except Exception:
                pass

        # Crash/auto-close watcher: EOF while STARTING or RUNNING means that
        # side ended. The X server dying is always an error; the guest exiting
        # 0 means the app finished (a CLI file run in a display is not a crash).
        if (
            session.status in (DeskStatus.STARTING, DeskStatus.RUNNING)
            and process.poll() is not None
        ):
            if kind == "x11":
                self._fail(
                    session, f"the X server exited (code {process.returncode})", session.log_tail
                )
                self._stop_sync(session, final_status=DeskStatus.ERROR)
                self._maybe_stop_pulseaudio()
                try:
                    x11_runtime.stop_activity(session.tag)
                except Exception:
                    pass
                return
            if process.returncode == 0:
                if session.keep_open:
                    # A GUI launcher may hand off to a daemon or an existing
                    # instance and exit 0. The display owns the window; keep the
                    # X server and Activity alive until the user presses Stop.
                    with self._lock:
                        session.app_exited = True
                    self._append_log_line(
                        session,
                        "app launcher exited (code 0); the display stays open",
                    )
                    self._notify_changed()
                    return
                self._append_log_line(session, "app launcher exited (code 0); closing the display")
                with self._lock:
                    session.status = DeskStatus.STOPPING
                self._stop_sync(session)
                self._maybe_stop_pulseaudio()
                self._notify_changed()
            else:
                self._fail(
                    session,
                    f"the display session exited (code {process.returncode})",
                    session.log_tail,
                )
                try:
                    x11_runtime.stop_activity(session.tag)
                except Exception:
                    pass
                self._stop_sync(session, final_status=DeskStatus.ERROR)
                self._maybe_stop_pulseaudio()

    def _watch_guest_notifications(self, session: DeskSession) -> None:
        """Daemon: tail the guest's notification log and forward each Notify.

        dbus-monitor (started by the display script) writes to
        ``/tmp/x11/notify-<display>.log`` inside the guest's /tmp; this thread
        parses new bytes and hands complete notifications to the manager's
        callback. It exits with the session; a missing file is not an error.
        """
        from .guest_notifications import NOTIFY_LOG_NAME, NotifyStreamParser

        tmp = x11_runtime.guest_tmp_dir(session.container, shared_tmp=session.shared_tmp)
        path = tmp / "x11" / NOTIFY_LOG_NAME.format(display=session.display)
        parser = NotifyStreamParser()
        position = 0
        last: tuple[str, str, str] | None = None
        while session.status in (DeskStatus.STARTING, DeskStatus.RUNNING):
            data = b""
            try:
                with path.open("rb") as fh:
                    fh.seek(position)
                    data = fh.read()
                    position = fh.tell()
            except OSError:
                pass
            if data:
                for line in data.decode("utf-8", "replace").splitlines():
                    parsed = parser.feed_line(line)
                    if parsed is None or parsed == last:
                        continue
                    last = parsed
                    callback = self.on_guest_notification
                    if callback is not None:
                        try:
                            callback(*parsed)
                        except Exception:
                            logger.debug("guest notification forward failed", exc_info=True)
            time.sleep(0.5)

"""Session failure, teardown and log-file cleanup."""

from __future__ import annotations

import logging
import os
import signal
import subprocess

from . import x11_runtime
from .models import MAX_LOG_BYTES, DeskSession, DeskStatus

logger = logging.getLogger(__name__)


class ProcessMixin:
    def _append_log_line(self, session: DeskSession, message: str) -> None:
        """Append a synthesized line to the durable log and live tail."""
        text = message.splitlines()[0][:400]
        session.log_tail.append(f"[app] {text}")
        with session._log_lock:
            log_file = session._log_file
            if log_file is not None:
                try:
                    if log_file.tell() < MAX_LOG_BYTES:
                        log_file.write(f"[app] {text}\n".encode())
                except (OSError, ValueError):
                    pass
        cb = self.on_log_line
        if cb is not None:
            try:
                cb()
            except Exception:
                pass

    def _fail(self, session: DeskSession, message: str, log_tail) -> None:
        if session.status is DeskStatus.STOPPING:
            return
        last = ""
        for line in reversed(log_tail):
            if line.strip():
                last = line.strip()
                break
        session.error = f"{message}: {last}" if last else message
        session.error = session.error.splitlines()[0][:200]
        session.status = DeskStatus.ERROR
        self._append_log_line(session, session.error)
        self._notify_changed()
        logger.warning("display: %s, %s", session.key, session.error)
        # Close the log handle so the fd is not pinned in the ERROR state.
        with session._log_lock:
            log_file, session._log_file = session._log_file, None
        if log_file is not None:
            try:
                log_file.close()
            except OSError:
                pass

    def _kill_session(self, session: DeskSession) -> None:
        """SIGKILL both process groups (startup failures must not orphan)."""
        for attr in ("_process", "_server_process"):
            process = getattr(session, attr)
            if process is None or process.poll() is not None:
                continue
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except OSError:
                pass
            try:
                process.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                logger.warning("display: %s process group refused to die", session.key)

    def _stop_sync(
        self, session: DeskSession, *, final_status: DeskStatus = DeskStatus.IDLE
    ) -> None:
        # SIGKILL both groups immediately; a polite TERM would linger behind the STOPPING spinner.
        for attr in ("_process", "_server_process"):
            process = getattr(session, attr)
            if process is None or process.poll() is not None:
                continue
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except OSError:
                pass
            try:
                process.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                logger.warning("display: %s process group refused to die", session.key)
        with session._log_lock:
            log_file, session._log_file = session._log_file, None
        if log_file is not None:
            try:
                log_file.close()
            except OSError:
                pass
        session._process = None
        session._server_process = None
        session._reader = None
        session._server_reader = None
        session.pid = None
        session.status = final_status
        # Remove the X socket/lock and the closed-window marker so the next start cannot collide.
        if session.tmpdir:
            try:
                x11_runtime.clean_x11_files(session.tmpdir, session.display)
            except Exception:
                pass
        try:
            x11_runtime.consume_closed_marker(session.tag)
        except Exception:
            pass
        # Every teardown path closes the native Activity window for this tag.
        try:
            x11_runtime.stop_activity(session.tag)
        except Exception:
            pass
        logger.info("display: %s stopped", session.key)

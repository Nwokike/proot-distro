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
        """A synthesized line for the durable log (and the live tail).

        The watcher's exit reason must survive the session: a cold reopen reads
        only the log file, so an in-memory ``session.error`` is not enough."""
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
        # The log handle must not leak into the ERROR state: the reader threads
        # are done with it (EOF path) or their writes no-op through the
        # OSError guard, and a leaked fd keeps the file pinned until the user
        # happens to press Stop.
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
        # SIGKILL both groups immediately: the owner wants instant teardown
        # ("kill a display and it really kills"), not a polite TERM that lingers
        # for seconds while the STOPPING spinner shows.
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
        # Remove the X socket/lock and any closed-window marker so the next
        # start does not collide with a dead display.
        if session.tmpdir:
            try:
                x11_runtime.clean_x11_files(session.tmpdir, session.display)
            except Exception:
                pass
        try:
            x11_runtime.consume_closed_marker(session.tag)
        except Exception:
            pass
        # A clean guest exit or a cancelled start must not leave the native
        # window behind: every teardown path closes the Activity for this tag.
        try:
            x11_runtime.stop_activity(session.tag)
        except Exception:
            pass
        logger.info("display: %s stopped", session.key)

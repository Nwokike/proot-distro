"""Live guest shells, kept across screens."""

from __future__ import annotations

import asyncio
import threading
import time
from collections import deque
from typing import Any

import flet as ft

from core import tokens
from services import session_service

SCROLLBACK_BYTES = tokens.SCROLLBACK_BYTES
FLUSH_INTERVAL = tokens.PTY_FLUSH_INTERVAL_SEC
FLUSH_BYTES = tokens.PTY_FLUSH_BYTES
REPLAY_FRAME = tokens.SCROLLBACK_REPLAY_FRAME_BYTES


@ft.observable
class SessionEntry:
    """One shell: process, scrollback and status."""

    def __init__(self, key: str, container: str):
        self.key = key
        self.container = container
        self.title = container
        self.options: dict | None = None
        self.scrollback: deque[bytes] = deque()
        self._scrollback_bytes = 0
        self.ready = False
        self.error = ""
        self.session: Any = None
        self.mt: Any = None
        self.wired = False
        self.loop: Any = None
        self.terminal_theme: str = ""
        self._pending = bytearray()
        self._pending_since = 0.0
        self._pending_lock = threading.Lock()
        self._closed = False
        self._replaying = False
        threading.Thread(target=self._flush_ticker, daemon=True).start()

    def feed(self, data: bytes) -> None:
        """Append PTY bytes; flush on size or from the ticker."""
        with self._pending_lock:
            if not self._pending:
                self._pending_since = time.monotonic()
            self._pending += data
            ready = len(self._pending) >= FLUSH_BYTES
        if ready:
            self.flush()

    def flush(self, send: bool = True) -> None:
        """Send the buffer as one widget write and one scrollback chunk."""
        with self._pending_lock:
            if not self._pending or self._closed:
                return
            data = bytes(self._pending)
            self._pending.clear()
        self._store_scrollback(data)
        if not send or self._replaying:
            return
        mt = self.mt
        if mt is None:
            return
        target = self.loop
        if target is None:
            return
        try:
            target.call_soon_threadsafe(mt.send_bytes, data)
        except RuntimeError:
            pass

    def _flush_ticker(self) -> None:
        while not self._closed:
            time.sleep(FLUSH_INTERVAL * 3)
            with self._pending_lock:
                due = bool(self._pending) and (
                    time.monotonic() - self._pending_since >= FLUSH_INTERVAL
                )
            if due:
                self.flush()

    def _store_scrollback(self, data: bytes) -> None:
        self.scrollback.append(data)
        self._scrollback_bytes += len(data)
        while self._scrollback_bytes > SCROLLBACK_BYTES and len(self.scrollback) > 1:
            self._scrollback_bytes -= len(self.scrollback.popleft())

    def clear_scrollback(self) -> None:
        """Drop the replay buffer and its byte budget."""
        self.scrollback.clear()
        self._scrollback_bytes = 0
        with self._pending_lock:
            self._pending.clear()

    def replay(self, send_bytes) -> None:
        """Replay the scrollback in bounded frames."""
        self._replaying = True
        try:
            self.flush(send=False)
            chunks = list(self.scrollback)
        finally:
            self._replaying = False
        batch = bytearray()
        for chunk in chunks:
            batch += chunk
            if len(batch) >= REPLAY_FRAME:
                send_bytes(bytes(batch))
                batch.clear()
        if batch:
            send_bytes(bytes(batch))

    def close(self) -> None:
        self.flush()
        self._closed = True


class SessionManager:
    """Opens, closes and switches guest shells."""

    def __init__(self):
        self.entries: dict[str, SessionEntry] = {}
        self._lock = threading.RLock()

    def _new_key(self, container: str) -> str:
        """A free session id for this container."""
        key = container
        n = 2
        while key in self.entries:
            key = f"{container}#{n}"
            n += 1
        return key

    async def open(
        self,
        container: str,
        options: dict | None = None,
        extra_env: dict[str, str] | None = None,
    ) -> SessionEntry:
        """Open a new shell with the dialog's login options."""
        loop = asyncio.get_running_loop()
        with self._lock:
            key = self._new_key(container)
            entry = SessionEntry(key, container)
            entry.options = dict(options) if options else None
            entry.loop = loop  # default loop owner until a terminal widget re-wires it
            self.entries[key] = entry

            if options:
                env, argv = session_service.session_argv_with_options(container, options)
            else:
                env, argv = session_service.session_argv(container)
            for env_key, env_value in (extra_env or {}).items():
                # The display's DISPLAY/PULSE must win over a stale user value;
                # user overrides are already applied by the argv hardening.
                env[env_key] = env_value

            def _on_bytes(data: bytes) -> None:
                entry.feed(data)

            def _record_exit(returncode: int | None) -> None:
                with self._lock:
                    self.entries.pop(entry.key, None)
                    entry.close()
                    session.stop()
                    remaining = [
                        k for k, e in self.entries.items() if e.ready or e.session is not None
                    ]
                try:
                    entry.ready = False
                    entry.session = None
                    entry.error = f"shell exited ({returncode})"
                    from core.state import state

                    if state.active_session == entry.key:
                        state.active_session = remaining[0] if remaining else None
                except RuntimeError:
                    pass

            def _on_exit(returncode: int | None) -> None:
                target = entry.loop or loop
                try:
                    target.call_soon_threadsafe(_record_exit, returncode)
                except RuntimeError:
                    pass

            session = session_service.ProotSession(argv, env, _on_bytes, _on_exit)
            try:
                session.start()
            except Exception:
                self.entries.pop(key, None)
                raise
            entry.session = session
            entry.ready = True
            entry.error = ""
            return entry

    def close(self, key: str) -> None:
        with self._lock:
            entry = self.entries.pop(key, None)
            if entry is None:
                return
            entry.flush()
            entry.close()
            entry.ready = False
            session, entry.session = entry.session, None
            if session is not None:
                session.stop()
            entry.wired = False
            entry.mt = None

    def close_all(self) -> None:
        with self._lock:
            keys = list(self.entries.keys())
        for key in keys:
            self.close(key)

    def set_title(self, key: str, title: str) -> None:
        with self._lock:
            entry = self.entries.get(key)
            if entry is not None and title:
                entry.title = title


_SHARED: SessionManager | None = None


def shared_manager() -> SessionManager:
    """The process-wide session registry."""
    global _SHARED
    if _SHARED is None:
        _SHARED = SessionManager()
    return _SHARED

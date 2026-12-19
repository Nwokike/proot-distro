"""Data model for an X11 display session."""

from __future__ import annotations

import asyncio
import logging
import os
import threading
from collections import deque
from dataclasses import dataclass, field
from enum import StrEnum

from . import x11_paths

logger = logging.getLogger(__name__)

MAX_LOG_LINES = 300
MAX_LOG_BYTES = 2 * 1024 * 1024
X11_READY_TIMEOUT = 20.0
MAX_DISPLAY_NUMBER = 99


class DeskStatus(StrEnum):
    IDLE = "idle"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    ERROR = "error"


@dataclass
class DeskSession:
    container: str
    key: str = ""  # "{container}:{display}"
    mode: str = "app"  # app | display
    desktop: bool = False
    fill_screen: bool = True
    app_command: str = ""
    display: int = 0
    tag: str = ""
    tmpdir: str = ""  # Host dir mounted as the guest /tmp.
    shared_tmp: bool = False
    status: DeskStatus = DeskStatus.IDLE
    error: str = ""
    login_options: dict = field(default_factory=dict)
    log_tail: deque[str] = field(default_factory=lambda: deque(maxlen=MAX_LOG_LINES))
    pid: int | None = None
    mic: bool = False
    guest_notifications: bool = False
    audio_latency_ms: int = 0
    audio_pm: int = 2
    audio_rate: int = 0
    audio_no_close_hack: bool = False
    mic_rate: int = 0
    mic_format: str = ""
    mic_channels: int = 0
    resample_method: str = ""
    _loop: asyncio.AbstractEventLoop | None = None
    _process: object | None = None
    _server_process: object | None = None
    _reader: object | None = None
    _server_reader: object | None = None
    _log_file: object | None = None
    _log_lock: object = field(default_factory=threading.Lock)
    _log_notify_at: float = 0.0
    # Set to cancel STARTING; Stop() joins the spawn thread before later stages can run.
    _cancel: object = field(default_factory=threading.Event)
    _spawn_thread: object | None = None


def session_key(container: str, display: int) -> str:
    return f"{container}:{display}"


def write_guest_script(container: str, script: str, display: int, *, shared_tmp: bool) -> str:
    """Write the guest script into the guest-visible ``/tmp`` and return its absolute guest path."""
    tmp = x11_paths.guest_tmp_dir(container, shared_tmp=shared_tmp)
    target = tmp / "x11" / f"run-display-{display}.sh"
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        # A non-root display user must create the DBus bus/env files here.
        os.chmod(target.parent, 0o1777)  # noqa: S103 - sticky world-writable guest /tmp
    except OSError:
        pass
    target.write_text(script, encoding="utf-8")
    return f"/tmp/x11/run-display-{display}.sh"  # noqa: S108 - guest path

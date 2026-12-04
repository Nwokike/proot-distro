"""DeskManager — N X11 display sessions per container (keyed `container:display`).

ARCHITECTURE: the X server is Termux:X11's Xlorie (`libXlorie.so` from the
``flet-x11`` extension), started by the app as an ``app_process`` child. The
display is a native Android Activity (``com.termux.x11.MainActivity``) shipped
inside the same APK, running in its own ``:x11`` process. The guest container
only runs the command (desktop or single app) and connects to the X Unix socket
in its own ``/tmp``; nothing X-related is installed in the guest. PulseAudio
still runs in the app from the ``flet-pulseaudio`` payload.

Lifecycle: IDLE → STARTING (start the server, wait for the socket, start the
guest and the Activity) → RUNNING → STOPPING → IDLE, or ERROR with a bounded log
tail and an explicit Retry. The guest tree is its own process group
(`start_new_session`), so SIGKILL tears it down; the X server has its own group.
Either side dying marks the session ERROR; the Activity's onDestroy marker closes
the session when the user exits the native window.

The manager is a process-wide singleton (like SessionManager): the FGS keeps the
process alive across activity destroy/recreate, so a reopened app re-adopts the
still-running display sessions instead of losing them.
"""

from __future__ import annotations

import asyncio
import logging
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
    key: str = ""  # "{container}:{display}" — the manager's dict key
    mode: str = "app"  # app | display (bare X server, terminal hand-off)
    app_command: str = ""  # the command this display runs
    display: int = 0
    tag: str = ""  # the Activity/server tag (multiple displays side by side)
    tmpdir: str = ""  # host dir the guest sees as /tmp (X socket lives here)
    shared_tmp: bool = False  # the guest /tmp is the app-wide shared dir
    status: DeskStatus = DeskStatus.IDLE
    error: str = ""
    login_options: dict = field(default_factory=dict)  # advanced proot login opts
    log_tail: deque[str] = field(default_factory=lambda: deque(maxlen=MAX_LOG_LINES))
    pid: int | None = None
    # PulseAudio shape (one app-wide daemon; a later display with a different
    # audio shape restarts it).
    mic: bool = False  # OFF at start; the toolbar/notification owns this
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
    _process: object | None = None  # the guest tree (proot session)
    _server_process: object | None = None  # app_process Xlorie server
    _reader: object | None = None  # guest log reader thread
    _server_reader: object | None = None  # server log reader thread
    _log_file: object | None = None
    _log_lock: object = field(default_factory=threading.Lock)
    _log_notify_at: float = 0.0  # 10 Hz coalescing of on_log_line
    # Cancel flag for the STARTING phase: Stop() sets it and joins the spawn
    # thread, so a cancelled start can never continue into the later stages.
    _cancel: object = field(default_factory=threading.Event)
    _spawn_thread: object | None = None


def session_key(container: str, display: int) -> str:
    return f"{container}:{display}"


def write_guest_script(container: str, script: str, display: int, *, shared_tmp: bool) -> str:
    """Write the guest script into the directory the guest sees as ``/tmp`` and
    return the guest-ABSOLUTE path.

    With ``--shared-tmp`` the guest ``/tmp`` is the app-wide shared dir, not the
    rootfs ``tmp``; writing into the rootfs would make the script invisible to
    the guest (on-device lesson from the Xvnc path)."""
    tmp = x11_paths.guest_tmp_dir(container, shared_tmp=shared_tmp)
    target = tmp / "x11" / f"run-display-{display}.sh"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(script, encoding="utf-8")
    return f"/tmp/x11/run-display-{display}.sh"  # noqa: S108 - guest path

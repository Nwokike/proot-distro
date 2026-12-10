"""Desk service — the embedded X11 display wrap.

Termux:X11's Xlorie (X server) runs in the app as an ``app_process`` child, and
the display is a native Android Activity (``com.termux.x11.MainActivity``) from
the ``flet-x11`` extension; PulseAudio still runs in the app from the
``flet-pulseaudio`` payload. The guest container only runs the command and
connects to the X Unix socket in its own ``/tmp``; nothing X-related is
installed in the guest. Pure service layer: controllers drive it, the UI
renders it. This package never imports proot_distro (sole-importer rule:
proot_service only).
"""

from .manager import DeskManager, DeskSession, DeskStatus, session_key, shared_manager
from .provision import (
    estimate_desktop_size,
    lock_conflict,
    package_manager_for,
    supported_desktops,
    unsupported_reason,
)
from .provision import install as install_desktop
from .provision import install_script as desktop_install_script
from .script import build_guest_script

__all__ = [
    "DeskManager",
    "DeskSession",
    "DeskStatus",
    "build_guest_script",
    "desktop_install_script",
    "estimate_desktop_size",
    "install_desktop",
    "lock_conflict",
    "package_manager_for",
    "session_key",
    "shared_manager",
    "supported_desktops",
    "unsupported_reason",
]

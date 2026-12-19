"""Desk service for the embedded X11 display.

Runs the X server and PulseAudio in the app while the guest connects over ``/tmp``.
This package never imports proot_distro.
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

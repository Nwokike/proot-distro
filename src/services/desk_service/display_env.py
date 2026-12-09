"""The guest-side environment of a running display — ONE source of truth.

The display session script exports exactly these values for the desktop
process, and every NEW shell opened while a display runs inherits them — so a
GUI app launched from any shell reaches the display (device 2026-11-14:
`firefox` → "no DISPLAY environment variable specified"). Keeping the strings
in one place means the script and the shell overlay cannot drift.

Xlorie listens on a Unix socket in the guest's ``/tmp`` (proot shares the host
filesystem), so ``DISPLAY`` is the plain ``:N`` form and there is no
``XAUTHORITY``: access is local-UID based and the socket is app-private.
"""

from __future__ import annotations

from core.constants import GUEST_X11_DIR
from services import compat_env

from .x11_paths import PULSE_TCP_PORT


def guest_display_env(display: int, *, pulse: bool = True, bus: bool = True) -> dict[str, str]:
    """DISPLAY (+ PULSE_SERVER, DBUS) for guest processes on `display`."""
    env = {"DISPLAY": f":{display}", **compat_env.PROOT_COMPAT_ENV}
    if bus:
        # The display script starts one session bus per display; shells (and
        # the apps they launch) must see the SAME bus, or Chromium's dbus
        # probes fail with "Failed to connect" (device 2026-11-13).
        env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={GUEST_X11_DIR}/bus-{display}"
    if pulse:
        env["PULSE_SERVER"] = f"127.0.0.1:{PULSE_TCP_PORT}"
    return env

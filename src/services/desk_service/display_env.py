"""Guest environment variables for a running display.

The display session script and shell overlay share these values so every process
sees the same display. Xlorie listens on a Unix socket in the guest ``/tmp``, so
``DISPLAY`` is the plain ``:N`` form and there is no ``XAUTHORITY``.
"""

from __future__ import annotations

from core.constants import GUEST_X11_DIR
from services import compat_env

from .x11_paths import PULSE_TCP_PORT


def guest_display_env(display: int, *, pulse: bool = True, bus: bool = True) -> dict[str, str]:
    """DISPLAY (+ PULSE_SERVER, DBUS) for guest processes on `display`."""
    env = {**compat_env.effective_env(), "DISPLAY": f":{display}"}
    if bus:
        # The display script starts one session bus per display; shells must use the same bus.
        env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={GUEST_X11_DIR}/bus-{display}"
    if pulse:
        env["PULSE_SERVER"] = f"127.0.0.1:{PULSE_TCP_PORT}"
    return env

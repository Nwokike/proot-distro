"""Guest script builder — what runs inside the container for one display.

THE DISPLAY SERVER RUNS IN THE APP (Termux:X11's Xlorie from the flet-x11
extension). The guest only runs the command and connects to the X Unix socket
in its own ``/tmp``:

- ``DISPLAY=:N`` — Xlorie's Unix socket at ``/tmp/.X11-unix/XN`` (proot shares
  the host filesystem, so guest ``/tmp`` is the directory the app passed as
  ``TMPDIR``). No unix-socket impersonation, no xauth: access is local-UID based
  and the socket is app-private.
- ``PULSE_SERVER=127.0.0.1:4713`` — the app-side PulseAudio daemon (guest apps
  that link libpulse play through the phone; no guest audio packages).

No python, no pip, no vendoring in the guest. Every UI-supplied value is
validated or shlex-quoted — the script runs as guest root inside proot, still
treat it as untrusted input.
"""

from __future__ import annotations

import shlex

from core.constants import GUEST_X11_DIR

from .display_env import guest_display_env

_SOCKET_WAIT_TRIES = 100
_SOCKET_WAIT_SECONDS = 0.1


def build_guest_script(
    *,
    display: int = 0,
    pulse: bool = True,
    notifications: bool = False,
    app_command: str | None = None,
) -> str:
    """The `/bin/sh` payload for one display session on DISPLAY=:{display}.

    `app_command` is the command this display runs (a desktop starter such as
    startxfce4 is just an app command now). `pulse` is the app-side daemon's
    actual state: PULSE_SERVER is only exported when it is listening.
    """
    if not isinstance(display, int) or not 0 <= display <= 99:
        raise ValueError(f"display must be an int 0-99, got {display!r}")
    if not (app_command or "").strip():
        raise ValueError("app_command must not be empty")
    child_cmd = f"sh -c {shlex.quote(app_command.strip())}"
    # A session bus for the WHOLE display (desktop and every later shell see
    # the same DBUS_SESSION_BUS_ADDRESS). dbus-run-session is the fallback:
    # it would give the desktop a bus the later shells cannot see.
    session_cmd = (
        f'if [ -n "${{DBUS_SESSION_BUS_ADDRESS:-}}" ] \\\n'
        f"   || ! command -v dbus-run-session >/dev/null 2>&1; then\n"
        f"  {child_cmd}\n"
        f"else\n"
        f"  dbus-run-session -- {child_cmd}\n"
        f"fi"
    )

    notify_block = ""
    if notifications:
        # Guest notifications (owner request 2026-11-17): watch the session bus
        # for Notify calls and log them; the app tails the log and forwards each
        # one to Android. Best effort: no dbus-monitor just means no forwarding.
        notify_block = (
            "if command -v dbus-monitor >/dev/null 2>&1; then\n"
            "  dbus-monitor --session"
            " \"type='method_call',interface='org.freedesktop.Notifications'\""
            ",member='Notify'\""
            f" > {GUEST_X11_DIR}/notify-{display}.log 2>&1 &\n"
            "fi\n"
        )

    guest_env = guest_display_env(display, pulse=pulse)
    bus = guest_env["DBUS_SESSION_BUS_ADDRESS"]
    pulse_line = (
        f"export PULSE_SERVER={guest_env['PULSE_SERVER']}\n" if "PULSE_SERVER" in guest_env else ""
    )
    return f"""set -u
export DISPLAY={guest_env["DISPLAY"]}
{pulse_line}export XDG_SESSION_TYPE=x11
export XDG_RUNTIME_DIR=/tmp/runtime-root
export NO_AT_BRIDGE=1
export GTK_A11Y=none
export LC_ALL=C.UTF-8
mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"
mkdir -p {GUEST_X11_DIR}

# The X server is started by the app before this script. Wait for its socket so
# a fast desktop starter does not race the X server and die with "cannot open
# display" (the app waits too; this covers the guest-side race).
i=0
while [ ! -S "/tmp/.X11-unix/X{display}" ] && [ "$i" -lt {_SOCKET_WAIT_TRIES} ]; do
  i=$((i + 1))
  sleep {_SOCKET_WAIT_SECONDS}
done
if [ ! -S "/tmp/.X11-unix/X{display}" ]; then
  echo "the X display socket /tmp/.X11-unix/X{display} did not appear" >&2
  exit 1
fi

# One session bus per display. Chromium and friends probe it on every start;
# without it they spam "Failed to connect to the bus" and lose portals/UPower.
if command -v dbus-daemon >/dev/null 2>&1; then
  dbus-daemon --session --address="{bus}" \\
    --nofork --print-address=1 >/dev/null 2>&1 &
  export DBUS_SESSION_BUS_ADDRESS="{bus}"
fi

{notify_block}{session_cmd} &
SESSION_PID=$!

# The session owns this script: when the app or the desktop exits, the guest
# tree exits and the manager closes the display.
wait "$SESSION_PID" 2>/dev/null
exit $?
"""

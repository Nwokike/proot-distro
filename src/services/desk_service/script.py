"""Guest script for one display: connect to Xlorie and run the command."""

from __future__ import annotations

import shlex

from core.constants import GUEST_X11_DIR
from services import compat_env

from .display_env import guest_display_env

_SOCKET_WAIT_TRIES = 100
_SOCKET_WAIT_SECONDS = 0.1


def build_guest_script(
    *,
    display: int = 0,
    pulse: bool = True,
    notifications: bool = False,
    single_app: bool = False,
    app_command: str | None = None,
) -> str:
    """The /bin/sh payload for one display session."""
    if not isinstance(display, int) or not 0 <= display <= 99:
        raise ValueError(f"display must be an int 0-99, got {display!r}")
    if not (app_command or "").strip():
        raise ValueError("app_command must not be empty")
    child_cmd = f"sh -c {shlex.quote(app_command.strip())}"
    # One bus for the desktop and every later shell.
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
        # Log Notify calls; the app forwards them (best effort).
        notify_block = (
            "if command -v dbus-monitor >/dev/null 2>&1; then\n"
            "  dbus-monitor --session "
            "\"type='method_call',interface='org.freedesktop.Notifications',member='Notify'\""
            f" > {GUEST_X11_DIR}/notify-{display}.log 2>&1 &\n"
            "fi\n"
        )

    single_app_block = ""
    if single_app:
        # Without a WM a single app keeps its own window size when the Android
        # window goes fullscreen; openbox/matchbox fills the screen instead.
        single_app_block = """# A single app has no desktop window manager.
if command -v openbox >/dev/null 2>&1; then
  mkdir -p /tmp/x11/openbox
  cat > /tmp/x11/openbox/rc.xml <<'OPENBOX'
<?xml version="1.0" encoding="UTF-8"?>
<openbox_config xmlns="http://openbox.org/3.4/rc">
  <applications>
    <application class="*">
      <decor>no</decor>
      <maximized>yes</maximized>
    </application>
  </applications>
</openbox_config>
OPENBOX
  openbox --config-file /tmp/x11/openbox/rc.xml >/dev/null 2>&1 &
  sleep 0.3
elif command -v matchbox-window-manager >/dev/null 2>&1; then
  matchbox-window-manager -use_titlebar no >/dev/null 2>&1 &
  sleep 0.3
fi
"""

    desktop_cache_block = ""
    base = app_command.strip().split()[0].rsplit("/", 1)[-1]
    if base in ("startxfce4", "startlxqt"):
        # Existing containers may predate the install-time icon fix. Rebuild
        # the caches before the session so libwnck finds a default icon.
        desktop_cache_block = """if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  for theme in /usr/share/icons/*; do
    [ -f "$theme/index.theme" ] || continue
    gtk-update-icon-cache -q -t "$theme" >/dev/null 2>&1 || true
  done
fi
if command -v update-mime-database >/dev/null 2>&1; then
  update-mime-database /usr/share/mime >/dev/null 2>&1 || true
fi
if command -v gdk-pixbuf-query-loaders >/dev/null 2>&1; then
  gdk-pixbuf-query-loaders --update-cache >/dev/null 2>&1 || true
fi
if command -v xfconf-query >/dev/null 2>&1; then
  xfconf-query -c xfwm4 -p /general/use_compositing -s false >/dev/null 2>&1 || true
fi
"""

    guest_env = guest_display_env(display, pulse=pulse)
    bus = guest_env["DBUS_SESSION_BUS_ADDRESS"]
    pulse_line = (
        f"export PULSE_SERVER={guest_env['PULSE_SERVER']}\n" if "PULSE_SERVER" in guest_env else ""
    )
    # C.UTF-8 is not present in every image (Manjaro warns on every line, and
    # GTK falls back to C). Set it only when the guest really has it; otherwise
    # leave the container's own locale alone.
    locale_block = """if command -v locale >/dev/null 2>&1; then
  if locale -a 2>/dev/null | grep -qx 'C.UTF-8'; then
    export LC_ALL=C.UTF-8
  elif locale -a 2>/dev/null | grep -qx 'C.utf8'; then
    export LC_ALL=C.utf8
  fi
else
  export LC_ALL=C.UTF-8
fi
"""
    return f"""set -u
{compat_env.exports()}
export DISPLAY={guest_env["DISPLAY"]}
{pulse_line}export XDG_SESSION_TYPE=x11
export XDG_RUNTIME_DIR=/tmp/runtime-$(id -u)
export NO_AT_BRIDGE=1
export GTK_A11Y=none
{locale_block}mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"
mkdir -p {GUEST_X11_DIR}

i=0
while [ ! -S "/tmp/.X11-unix/X{display}" ] && [ "$i" -lt {_SOCKET_WAIT_TRIES} ]; do
  i=$((i + 1))
  sleep {_SOCKET_WAIT_SECONDS}
done
if [ ! -S "/tmp/.X11-unix/X{display}" ]; then
  echo "the X display socket /tmp/.X11-unix/X{display} did not appear" >&2
  exit 1
fi

if command -v dbus-daemon >/dev/null 2>&1; then
  dbus-daemon --session --address="{bus}" \\
    --nofork --print-address=1 >/dev/null 2>&1 &
  export DBUS_SESSION_BUS_ADDRESS="{bus}"
  if command -v dbus-update-activation-environment >/dev/null 2>&1; then
    dbus-update-activation-environment --all >/dev/null 2>&1 || true
  fi
fi

{desktop_cache_block}{single_app_block}{notify_block}{session_cmd} &
SESSION_PID=$!

wait "$SESSION_PID" 2>/dev/null
exit $?
"""

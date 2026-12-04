"""The embedded X11 runtime facade (Xlorie + PulseAudio).

Existing imports in the app and tests use this module; it re-exports the
helpers from ``flet-x11`` and the PulseAudio payload so the display manager does
not depend on the old Xvnc modules.
"""

from __future__ import annotations

from flet_x11.activity import (
    ACTION_STOP,
    consume_closed_marker,
    open_preferences,
    safe_tag,
    start_activity,
    stop_activity,
)
from flet_x11.paths import (
    X11UnavailableError,
    apk_path,
    files_dir,
    host_package,
    native_library_dir,
)
from flet_x11.server import (
    clean_display_files,
    server_argv,
    server_env,
    socket_path,
    start_server,
    stop_process,
    wait_for_socket,
)

from . import x11_paths
from .pulse import (
    probe_pulseaudio,
    pulseaudio_command,
    request_mic_permission,
    write_pulse_config,
)
from .x11_paths import (
    PULSE_TCP_PORT,
    clean_x11_files,
    ensure_font_dir,
    ensure_pa_libs,
    ensure_ttf_dir,
    ensure_xkb_dir,
    guest_tmp_dir,
    module_path,
    native_dir,
    pulseaudio_binary,
    spawn,
    x11_socket,
)

__all__ = [
    "ACTION_STOP",
    "PULSE_TCP_PORT",
    "X11UnavailableError",
    "apk_path",
    "clean_display_files",
    "clean_x11_files",
    "consume_closed_marker",
    "ensure_font_dir",
    "ensure_pa_libs",
    "ensure_ttf_dir",
    "ensure_xkb_dir",
    "files_dir",
    "guest_tmp_dir",
    "host_package",
    "module_path",
    "native_dir",
    "native_library_dir",
    "open_preferences",
    "probe_pulseaudio",
    "pulseaudio_binary",
    "pulseaudio_command",
    "request_mic_permission",
    "safe_tag",
    "server_argv",
    "server_env",
    "socket_path",
    "spawn",
    "start_activity",
    "start_server",
    "stop_activity",
    "stop_process",
    "wait_for_socket",
    "write_pulse_config",
    "x11_paths",
    "x11_socket",
]

"""Native paths for the embedded X11 display: libXlorie, PulseAudio, data.

This replaces the old Xvnc path module. The X server is ``libXlorie.so`` from
the ``flet-x11`` extension; PulseAudio still comes from the
``flet-pulseaudio`` payload wheel. Both are reached through the APK's
native-library directory, which Android extracts because the app uses legacy
native-library packaging.
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
from pathlib import Path

from core import storage_paths

logger = logging.getLogger(__name__)

PULSE_TCP_PORT = 4713


def native_dir() -> Path:
    """The APK's extracted native-library dir (empty unless on a packaged app)."""
    from core.proot_probe import _native_library_dir

    native = _native_library_dir()
    if native is None or not native.is_dir():
        raise RuntimeError(
            "the display payloads ship inside the Android app; they are not "
            "available in this environment"
        )
    return native


def pulseaudio_binary() -> Path:
    binary = native_dir() / "libpulseaudio.so"
    if not binary.is_file():
        raise RuntimeError(f"libpulseaudio.so missing from {binary.parent}")
    return binary


def module_path(name: str) -> Path:
    """One PulseAudio module from the wheel (absolute path)."""
    if "/" in name or not name.endswith(".so"):
        raise ValueError(f"module name must be a bare basename.so: {name!r}")
    path = native_dir() / name
    if not path.is_file():
        raise RuntimeError(f"{name} missing from {path.parent}")
    return path


def _payload_env(native: Path) -> dict[str, str]:
    """The exec env for the payloads: our libs on the linker path, app dirs as
    the writable homes (the payloads were built for the Termux prefix, whose
    paths do not exist here — everything they touch must be redirected)."""
    env = dict(os.environ)
    runtime = storage_paths.support_root() / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    ld = [str(native), str(runtime)]
    if os.environ.get("LD_LIBRARY_PATH"):
        ld.append(os.environ["LD_LIBRARY_PATH"])
    env["LD_LIBRARY_PATH"] = ":".join(ld)
    env["HOME"] = str(storage_paths.data_root())
    env["TMPDIR"] = str(storage_paths.temp_root())
    xdg = runtime / "xdg"
    xdg.mkdir(parents=True, exist_ok=True)
    env["XDG_RUNTIME_DIR"] = str(xdg)
    return env


def ensure_pa_libs() -> Path:
    """Stage the PulseAudio closure into its own linker path (libcrypto-free)."""
    import flet_pulseaudio  # type: ignore[import-not-found]

    native = native_dir()
    runtime = storage_paths.support_root() / "runtime"
    dest = runtime / "pa-libs"
    version = str(getattr(flet_pulseaudio, "PA_VERSION", ""))
    marker = dest / ".version"
    if marker.is_file() and marker.read_text(encoding="utf-8").strip() == version:
        return dest
    if dest.exists():
        shutil.rmtree(dest, ignore_errors=True)
    dest.mkdir(parents=True, exist_ok=True)
    for name in getattr(flet_pulseaudio, "LIBS", []):
        src = native / name
        if src.is_file():
            (dest / name).write_bytes(src.read_bytes())
    marker.write_text(version, encoding="utf-8")
    logger.info("pulseaudio libs staged at %s (%s)", dest, version)
    return dest


# ── data (xkb / fonts) ───────────────────────────────────────────────────────


def _runtime_root() -> Path:
    runtime = storage_paths.support_root() / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    return runtime


def ensure_xkb_dir() -> Path | None:
    """Stage xkeyboard-config for the server's XKB_CONFIG_ROOT."""
    from flet_x11 import data

    return data.ensure_xkb_dir(_runtime_root())


def ensure_font_dir() -> Path | None:
    """Stage the bundled X bitmap fonts for the server's -fp."""
    from flet_x11 import data

    return data.ensure_core_fonts_dir(_runtime_root())


def ensure_ttf_dir() -> Path | None:
    """Stage the bundled DejaVu TTF fonts for guest Xft/fontconfig apps."""
    from flet_x11 import data

    return data.ensure_ttf_dir(_runtime_root())


# ── guest /tmp and X socket ──────────────────────────────────────────────────


def guest_tmp_dir(container: str, *, shared_tmp: bool) -> Path:
    """The host directory the guest sees as ``/tmp``.

    ``session_service.argv`` binds the app-wide ``shared-tmp`` to the guest
    ``/tmp`` when ``--shared-tmp`` is on; otherwise the guest's ``/tmp`` is the
    rootfs ``tmp``. The X socket and the guest script must live in whichever
    directory the guest actually sees, or the session cannot connect.
    """
    if shared_tmp:
        path = storage_paths.data_root() / "shared-tmp"
    else:
        path = storage_paths.containers_dir() / container / "rootfs" / "tmp"
    path.mkdir(parents=True, exist_ok=True)
    try:
        path.chmod(0o1777)
    except OSError:
        pass
    return path


def x11_socket(tmpdir: str | Path, display: int) -> Path:
    from flet_x11.server import socket_path

    return socket_path(tmpdir, display)


def clean_x11_files(tmpdir: str | Path, display: int) -> None:
    from flet_x11.server import clean_display_files

    clean_display_files(tmpdir, display)


def spawn(argv: list[str], env: dict[str, str]) -> subprocess.Popen:
    """One payload process in its own group (the desk manager kills groups)."""
    return subprocess.Popen(  # noqa: S603 - our own pinned payload binaries
        argv,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        close_fds=True,
        start_new_session=True,
    )

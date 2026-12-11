"""Environment that makes GUI apps work under proot.

These are runtime switches, not patches:
- Electron 5+ reads ELECTRON_DISABLE_SANDBOX and appends --no-sandbox itself.
- Firefox needs its content/RDD/utility sandboxes off under proot, plus the
  proot-specific MOZ_FAKE_NO_SANDBOX switch (termux/proot#139).
- Chromium wrappers that honour CHROMIUM_FLAGS get the same treatment.
- QtWebEngine apps (Falkon, qutebrowser) read QTWEBENGINE_* instead.
- Glycin's image-loader sandbox cannot run inside proot; its documented
  GLYCIN_DISABLE_SANDBOX sentinel keeps XFCE's icon path alive.
- Xlorie is a software X server: force software GL and X11 backends so apps do
  not try (and fail) to create a GPU/Wayland context.
"""

from __future__ import annotations

import shlex
from pathlib import Path

PROOT_COMPAT_ENV: dict[str, str] = {
    "ELECTRON_DISABLE_SANDBOX": "1",
    "MOZ_DISABLE_CONTENT_SANDBOX": "1",
    "MOZ_DISABLE_RDD_SANDBOX": "1",
    "MOZ_DISABLE_UTILITY_SANDBOX": "1",
    "MOZ_FAKE_NO_SANDBOX": "1",
    "MOZ_SHM_NO_SEALS": "1",
    "MOZ_CRASHREPORTER_DISABLE": "1",
    "MOZ_ENABLE_WAYLAND": "0",
    "GIO_USE_VOLUME_MONITOR": "unix",
    "GVFS_DISABLE_FUSE": "1",
    "WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS": "1",
    "WEBKIT_FORCE_SANDBOX": "0",
    "CHROMIUM_FLAGS": "--no-sandbox --disable-dev-shm-usage",
    # Alpine's /usr/bin/chromium launcher overwrites CHROMIUM_FLAGS from
    # /etc/chromium/chromium.conf and appends this variable instead.
    "CHROMIUM_USER_FLAGS": "--no-sandbox --disable-dev-shm-usage",
    # QtWebEngine (Falkon, qutebrowser) ignores a plain app argument when the
    # launcher does not pass one; these are its documented sandbox opt-outs.
    "QTWEBENGINE_DISABLE_SANDBOX": "1",
    "QTWEBENGINE_CHROMIUM_FLAGS": "--no-sandbox --disable-dev-shm-usage",
    # Glycin (gdk-pixbuf's PNG/SVG loader) starts bwrap, which cannot nest
    # inside proot; XFCE's libwnck icon fallback aborts without this. The
    # sentinel is glycin's documented opt-out, not a free-form switch.
    "GLYCIN_DISABLE_SANDBOX": "i-know-the-risks",
    "LIBGL_ALWAYS_SOFTWARE": "1",
    "GDK_BACKEND": "x11",
    "QT_QPA_PLATFORM": "xcb",
}

PROFILE_PATH = "etc/profile.d/99-proot-compat.sh"
CHROMIUM_DROPIN = "etc/chromium.d/99-proot"


def exports() -> str:
    """Shell exports for the display script and the guest profile."""
    return "\n".join(
        f"export {key}={shlex.quote(value)}" for key, value in PROOT_COMPAT_ENV.items()
    )


def ensure_profile_script(rootfs: Path) -> Path | None:
    """Write the container-wide profile drop-in; idempotent, user-removable."""
    target = Path(rootfs) / PROFILE_PATH
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        text = "# proot-distro app compatibility; remove this file to disable.\n"
        text += exports() + "\n"
        if not target.is_file() or target.read_text(encoding="utf-8") != text:
            target.write_text(text, encoding="utf-8")
        return target
    except OSError:
        return None


def ensure_chromium_dropin(rootfs: Path) -> Path | None:
    """Debian/Ubuntu's chromium wrapper reads /etc/chromium.d/*."""
    folder = Path(rootfs) / "etc/chromium.d"
    if not folder.is_dir():
        return None
    target = folder / "99-proot"
    text = 'CHROMIUM_FLAGS="$CHROMIUM_FLAGS --no-sandbox --disable-dev-shm-usage"\n'
    try:
        if not target.is_file() or target.read_text(encoding="utf-8") != text:
            target.write_text(text, encoding="utf-8")
        return target
    except OSError:
        return None

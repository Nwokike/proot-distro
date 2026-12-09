"""Package-manager detection from the container rootfs itself."""

from __future__ import annotations

from pathlib import Path

PM_BINARIES = {
    "apt-get": ("usr/bin/apt-get",),
    "apk": ("sbin/apk", "usr/sbin/apk"),
    "dnf": ("usr/bin/dnf",),
    "pacman": ("usr/bin/pacman",),
    "zypper": ("usr/bin/zypper",),
    "xbps": ("usr/bin/xbps-install",),
}


def detect_package_manager(rootfs: Path) -> str | None:
    for pm, paths in PM_BINARIES.items():
        if any((rootfs / path).is_file() for path in paths):
            return pm
    return None

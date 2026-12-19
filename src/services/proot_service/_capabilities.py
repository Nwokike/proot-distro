"""Per-container capability probe based on rootfs filesystem reads only."""

from __future__ import annotations

import logging
from pathlib import Path

from services import desktop_catalog, distro_detect

from ._core import _imp

logger = logging.getLogger(__name__)


def guest_capabilities(name: str) -> dict:
    """Return OS identity and desktop capability information for a container."""
    paths = _imp("proot_distro.paths")
    guestfile = _imp("proot_distro.guestfile")
    rootfs = Path(paths.container_rootfs(name))
    if not rootfs.is_dir():
        raise RuntimeError(f"container '{name}' has no rootfs at {rootfs}")

    os_release: dict[str, str] = {}
    try:
        raw = guestfile.read_guest_file(rootfs, "etc/os-release") or guestfile.read_guest_file(
            rootfs, "usr/lib/os-release"
        )
        if raw:
            for line in raw.splitlines():
                if "=" in line and not line.startswith("#"):
                    key, _, value = line.partition("=")
                    os_release[key.strip()] = value.strip().strip('"').strip("'")
    except Exception as exc:
        logger.debug("os-release unreadable for %s: %r", name, exc)

    installed_ids = desktop_catalog.detect_installed(rootfs)
    installed = installed_ids[0] if installed_ids else ""
    recipe = desktop_catalog.BY_ID.get(installed)
    return {
        "os": {
            "distro_id": os_release.get("ID", ""),
            "distro_like": os_release.get("ID_LIKE", ""),
            "version_id": os_release.get("VERSION_ID", ""),
            "pretty_name": os_release.get("PRETTY_NAME", ""),
        },
        "rootfs": str(rootfs),
        "pm": distro_detect.detect_package_manager(rootfs),
        "desktops": {item.id: item.id in installed_ids for item in desktop_catalog.BUILTIN_RECIPES},
        "desktop": recipe.label if recipe else "",
        "desktop_id": installed,
        "has_desktop": bool(installed),
        "starter": recipe.start_command if recipe else "",
    }


def arch_choices() -> tuple[str, ...]:
    """Return accepted architecture spellings. "host" means use the device architecture."""
    arch = _imp("proot_distro.arch")
    normalized = arch.normalize_arch
    native = sorted(arch._KNOWN_ARCHS)
    docker = sorted(arch._DOCKER_TO_PROOT)
    choices = ["host"]
    for name in native:
        if normalized(name) and name not in choices:
            choices.append(name)
    for name in docker:
        if normalized(name) and name not in choices:
            choices.append(name)
        prefixed = f"linux/{name}"
        if normalized(prefixed) and prefixed not in choices:
            choices.append(prefixed)
    return tuple(choices)


def host_arch() -> str:
    """Return the host CPU architecture name used by proot-distro."""
    return _imp("proot_distro.arch").get_device_cpu_arch()

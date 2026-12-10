"""Minimal desktop provisioning; recipes live in desktop_catalog."""

from __future__ import annotations

import asyncio
import logging
import re
from pathlib import Path

import httpx

from services import desktop_catalog, desktop_setup, session_service

logger = logging.getLogger(__name__)

MOZILLA_KEY_URL = "https://packages.mozilla.org/apt/repo-signing-key.gpg"
MOZILLA_KEYRING = "etc/apt/keyrings/packages.mozilla.org.asc"
MOZILLA_SOURCES = "etc/apt/sources.list.d/mozilla.sources"
MOZILLA_PREFS = "etc/apt/preferences.d/mozilla"

# Fallback for old cached probes that predate the rootfs binary detection.
_PM_BY_ID = {
    "alpine": "apk",
    "debian": "apt-get",
    "ubuntu": "apt-get",
    "linuxmint": "apt-get",
    "pop": "apt-get",
    "kali": "apt-get",
    "fedora": "dnf",
    "rhel": "dnf",
    "centos": "dnf",
    "rocky": "dnf",
    "alma": "dnf",
    "arch": "pacman",
    "manjaro": "pacman",
    "endeavouros": "pacman",
    "opensuse": "zypper",
    "sles": "zypper",
    "void": "xbps",
}


def package_manager_for(caps: dict) -> str | None:
    pm = str(caps.get("pm") or "")
    if pm in desktop_setup.PM_INSTALL:
        return pm
    os_info = caps.get("os") or {}
    for key in (os_info.get("distro_id"), *(os_info.get("distro_like") or "").split()):
        manager = _PM_BY_ID.get((key or "").strip().lower())
        if manager:
            return manager
    return None


def supported_desktops(caps: dict) -> tuple[str, ...]:
    pm = package_manager_for(caps)
    if pm is None:
        return ()
    return tuple(
        recipe.id
        for recipe in desktop_catalog.BUILTIN_RECIPES
        if desktop_catalog.available(recipe, pm)
    )


def unsupported_reason(caps: dict) -> str | None:
    if caps.get("error"):
        return f"Could not inspect this container: {caps['error']}"
    if package_manager_for(caps) is None:
        return (
            "This container has no supported package manager, so a desktop cannot "
            "be installed. Use another image, or register a desktop you installed "
            "with a custom script."
        )
    return None


def _os_id(caps: dict) -> str:
    return str((caps.get("os") or {}).get("distro_id") or "")


def write_mozilla_repo(rootfs: Path, key: bytes) -> None:
    """Install Mozilla's apt repo into a rootfs (Ubuntu's firefox is a snap)."""
    keyring = Path(rootfs) / MOZILLA_KEYRING
    sources = Path(rootfs) / MOZILLA_SOURCES
    prefs = Path(rootfs) / MOZILLA_PREFS
    for path in (keyring, sources, prefs):
        path.parent.mkdir(parents=True, exist_ok=True)
    keyring.write_bytes(key)
    if not sources.is_file():
        sources.write_text(
            "Types: deb\n"
            "URIs: https://packages.mozilla.org/apt\n"
            "Suites: mozilla\n"
            "Components: main\n"
            "Signed-By: /etc/apt/keyrings/packages.mozilla.org.asc\n",
            encoding="utf-8",
        )
    if not prefs.is_file():
        prefs.write_text(
            "Package: *\nPin: origin packages.mozilla.org\nPin-Priority: 1000\n",
            encoding="utf-8",
        )


def _ensure_mozilla_repo(caps: dict) -> bool:
    """Fetch the key once and place the repo files before apt runs."""
    if package_manager_for(caps) != "apt-get" or _os_id(caps) != "ubuntu":
        return False
    rootfs = Path(str(caps.get("rootfs") or ""))
    if not rootfs.is_dir():
        return False
    keyring = rootfs / MOZILLA_KEYRING
    sources = rootfs / MOZILLA_SOURCES
    prefs = rootfs / MOZILLA_PREFS
    if keyring.is_file() and sources.is_file() and prefs.is_file():
        return True
    try:
        response = httpx.get(
            MOZILLA_KEY_URL,
            headers={"User-Agent": "proot-distro-app"},
            timeout=20.0,
            follow_redirects=True,
        )
        response.raise_for_status()
        key = response.content
        if b"BEGIN PGP PUBLIC KEY BLOCK" not in key:
            raise ValueError("the Mozilla key response was not a public key")
        write_mozilla_repo(rootfs, key)
        return True
    except Exception as exc:
        logger.warning("Mozilla apt repo unavailable: %s", exc)
        return False


def install_script(caps: dict, desktop_env: str = "xfce", edited_script: str | None = None) -> str:
    recipe = desktop_catalog.BY_ID.get(desktop_env)
    pm = package_manager_for(caps)
    if recipe is None or pm is None or not desktop_catalog.available(recipe, pm):
        if edited_script is not None and edited_script.strip():
            return edited_script
        if recipe is None:
            raise ValueError(f"unknown desktop {desktop_env!r}")
        if pm is None:
            raise ValueError(unsupported_reason(caps))
        raise ValueError(f"{recipe.label} is not available for this package manager")
    return desktop_setup.script_for(recipe, pm, os_id=_os_id(caps), edited_script=edited_script)


def size_command(caps: dict, desktop_env: str = "xfce") -> str | None:
    recipe = desktop_catalog.BY_ID.get(desktop_env)
    pm = package_manager_for(caps)
    if recipe is None or pm is None or not desktop_catalog.available(recipe, pm):
        return None
    return desktop_setup.simulate_command(recipe, pm, os_id=_os_id(caps))


async def install(
    container: str,
    caps: dict,
    desktop_env: str = "xfce",
    on_chunk=None,
    on_start=None,
    edited_script: str | None = None,
) -> dict:
    if edited_script is None:
        await asyncio.to_thread(_ensure_mozilla_repo, caps)
    script = install_script(caps, desktop_env, edited_script=edited_script)
    return await asyncio.to_thread(
        session_service.command_capture,
        container,
        ["/bin/sh", "-lc", script],
        timeout=None,
        on_chunk=on_chunk,
        on_start=on_start,
    )


def _mb(value: str, unit: str) -> int:
    factor = {"K": 1 / 1024, "M": 1, "G": 1024}[unit.upper()]
    return round(float(value) * factor)


def _first(text: str, pattern: str) -> int | None:
    match = re.search(pattern, text, re.IGNORECASE)
    return _mb(match.group(1), match.group(2)) if match else None


def parse_size_output(command: str, output: str) -> dict:
    """Best-effort download/installed MB from a package-manager dry run."""
    text = output.replace(",", "")
    download: int | None = None
    installed: int | None = None
    if "apt-get" in command:
        download = _first(text, r"Need to get ([\d.]+)\s*([KMG])i?B")
        installed = _first(text, r"After this operation,?\s*([\d.]+)\s*([KMG])i?B")
    elif "dnf" in command:
        download = _first(text, r"Total download size:\s*([\d.]+)\s*([KMG])")
        installed = _first(text, r"Installed size:\s*([\d.]+)\s*([KMG])")
    elif "zypper" in command:
        download = _first(text, r"Overall download size:\s*([\d.]+)\s*([KMG])i?B")
        installed = _first(text, r"additional ([\d.]+)\s*([KMG])i?B")
    elif "xbps" in command:
        download = _first(text, r"Size to download:\s*([\d.]+)\s*([KMG])")
        installed = _first(text, r"Size required on disk:\s*([\d.]+)\s*([KMG])")
    elif "pacman" in command or "apk" in command:
        # Neither dry-run prints a reliable download/installed delta in a
        # form we can label "exact"; the chooser keeps the estimate instead.
        pass
    if (
        download is None
        and installed is None
        and re.search(r"Nothing to do|0 upgraded,? 0 newly installed", text, re.IGNORECASE)
    ):
        return {"download_mb": 0, "installed_mb": 0}
    return {"download_mb": download, "installed_mb": installed}


async def estimate_desktop_size(container: str, caps: dict, desktop_env: str) -> dict | None:
    """Run the package manager's dry-run and parse its own size summary."""
    command = size_command(caps, desktop_env)
    if command is None:
        return None
    await asyncio.to_thread(_ensure_mozilla_repo, caps)
    result = await asyncio.to_thread(
        session_service.command_capture,
        container,
        ["/bin/sh", "-lc", command],
        timeout=90.0,
    )
    # A dry-run may legitimately exit nonzero: `dnf --assumeno` answers "no"
    # after printing the exact sizes. Parse its output anyway.
    if result.get("timed_out"):
        return None
    output = str(result.get("output") or "")
    if not output.strip():
        return None
    parsed = parse_size_output(command, output)
    if parsed["download_mb"] is None and parsed["installed_mb"] is None:
        return None
    return parsed

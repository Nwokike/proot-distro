"""Minimal desktop provisioning; recipes live in desktop_catalog."""

from __future__ import annotations

import asyncio
import logging
import re
import threading
from pathlib import Path

import httpx

from services import desktop_catalog, desktop_setup, session_service

logger = logging.getLogger(__name__)

# apt, zypper and pacman take one system-wide lock per container, so a size
# dry-run and an install in the same container must never overlap. The lock is
# per container (rootfs), not global: different containers stay parallel.
_STATE_LOCK = threading.Lock()
_OP_LOCKS: dict[str, threading.Lock] = {}
_ACTIVE_ESTIMATES: dict[str, object] = {}
_INSTALLING: set[str] = set()

_LOCK_MARKERS = (
    "system management is locked",
    "could not get lock",
    "is held by process",
    "unable to lock directory",
    "database is locked",
    "unable to lock database",
    "could not lock database",
)


def _op_lock(container: str) -> threading.Lock:
    with _STATE_LOCK:
        return _OP_LOCKS.setdefault(container, threading.Lock())


def _is_installing(container: str) -> bool:
    with _STATE_LOCK:
        return container in _INSTALLING


def _begin_install(container: str) -> None:
    """Mark an install and stop its live size check, which holds the lock."""
    with _STATE_LOCK:
        _INSTALLING.add(container)
        session = _ACTIVE_ESTIMATES.get(container)
    if session is not None:
        try:
            session.stop()
        except Exception as exc:
            logger.debug("size check stop failed for %s: %r", container, exc)


def _end_install(container: str) -> None:
    with _STATE_LOCK:
        _INSTALLING.discard(container)


def lock_conflict(output: str) -> str | None:
    """The friendly message when another package manager holds the lock."""
    text = (output or "").lower()
    if any(marker in text for marker in _LOCK_MARKERS):
        return (
            "Another package manager is using this container. "
            "Wait for it to finish, then tap Retry."
        )
    return None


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
    if recipe is not None and desktop_catalog.blocked(recipe, pm):
        raise ValueError(f"{recipe.label} cannot start under proot in this container")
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
    if pm in ("pacman", "apk"):
        # pacman -Sp takes db.lck (trans_init) and apk --simulate gives no
        # reliable delta; don't race the install for a number we can't use.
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
    script = install_script(caps, desktop_env, edited_script=edited_script)
    # The sheet always passes the script it shows, so this must run for edited
    # scripts too; otherwise Ubuntu installs its snap wrapper instead.
    if package_manager_for(caps) == "apt-get" and _os_id(caps) == "ubuntu":
        repo_ready = await asyncio.to_thread(_ensure_mozilla_repo, caps)
        wants_firefox = "firefox" in script and "firefox-esr" not in script
        if not repo_ready and wants_firefox:
            raise ValueError(
                "Mozilla's apt repository is unavailable; connect to the internet and try again"
            )

    def _run() -> dict:
        _begin_install(container)
        try:
            with _op_lock(container):
                logger.info("desktop install start: %s (%s)", container, desktop_env)
                return session_service.command_capture(
                    container,
                    ["/bin/sh", "-lc", script],
                    timeout=None,
                    on_chunk=on_chunk,
                    on_start=on_start,
                )
        finally:
            _end_install(container)

    return await asyncio.to_thread(_run)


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

    def _run() -> dict | None:
        if _is_installing(container):
            return None
        with _op_lock(container):
            if _is_installing(container):
                return None
            logger.info("desktop size check start: %s (%s)", container, desktop_env)

            def _on_start(session) -> None:
                with _STATE_LOCK:
                    _ACTIVE_ESTIMATES[container] = session

            try:
                return session_service.command_capture(
                    container,
                    ["/bin/sh", "-lc", command],
                    timeout=90.0,
                    on_start=_on_start,
                )
            finally:
                with _STATE_LOCK:
                    _ACTIVE_ESTIMATES.pop(container, None)
                logger.info("desktop size check end: %s", container)

    result = await asyncio.to_thread(_run)
    if result is None:
        return None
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

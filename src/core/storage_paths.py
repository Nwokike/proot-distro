"""Map proot-distro onto Flet's data/cache/temp roots.

The env contract is applied before proot_distro is imported; an unset root
fails loudly instead of inventing a path.
"""

from __future__ import annotations

import importlib
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

PACKAGE_NAME = "ng.kiri.prootdistro"


def _env_path(var: str, what: str) -> Path:
    env = os.environ.get(var)
    if not env:
        raise RuntimeError(
            f"{var} is not set; proot-distro {what} must live in the Flet "
            "app-storage locations (run via `flet run`; the packaged app "
            "sets them automatically)."
        )
    p = Path(env)
    p.mkdir(parents=True, exist_ok=True)
    return p


def data_root() -> Path:
    """Durable application data (`FLET_APP_STORAGE_DATA`)."""
    return _env_path("FLET_APP_STORAGE_DATA", "containers and state")


def cache_root() -> Path:
    """Regenerable OCI/install cache (`FLET_APP_STORAGE_CACHE`)."""
    return _env_path("FLET_APP_STORAGE_CACHE", "the OCI cache")


def temp_root() -> Path:
    """Throwaway scratch space (`FLET_APP_STORAGE_TEMP`)."""
    return _env_path("FLET_APP_STORAGE_TEMP", "temporary files")


def support_root() -> Path:
    """Alias of data_root() — staged runtime libs live in durable data."""
    return data_root()


def xdg_data_home() -> Path:
    """proot-distro's RUNTIME_DIR root — the data root itself."""
    return data_root()


def xdg_cache_home() -> Path:
    """proot-distro's BASE_CACHE_DIR root — the cache root itself."""
    return cache_root()


def containers_dir() -> Path:
    """`containers/<name>/` as upstream composes it under our XDG data root."""
    p = xdg_data_home() / "proot-distro" / "containers"
    p.mkdir(parents=True, exist_ok=True)
    return p


def proot_tmp_dir() -> Path:
    """Temporary directory the proot process itself works in — temp."""
    return temp_root()


def exports_root() -> Path:
    """Staging for archives (backup/restore) before hand-off — temp."""
    p = temp_root() / "exports"
    p.mkdir(parents=True, exist_ok=True)
    return p


def prune_display_logs(keep_per_container: int = 3, keep_days: int = 7) -> int:
    """Keep the newest display logs per container and drop old ones."""
    import time

    folder = data_root() / "display-logs"
    if not folder.is_dir():
        return 0
    cutoff = time.time() - keep_days * 86400
    by_container: dict[str, list] = {}
    removed = 0
    for path in folder.glob("*.log*"):
        try:
            if path.stat().st_mtime < cutoff:
                path.unlink(missing_ok=True)
                removed += 1
                continue
        except OSError:
            continue
        name = path.name.split(".log", 1)[0]
        by_container.setdefault(name, []).append(path)
    for paths in by_container.values():
        for path in sorted(paths, key=lambda p: p.stat().st_mtime, reverse=True)[
            keep_per_container:
        ]:
            try:
                path.unlink(missing_ok=True)
                removed += 1
            except OSError:
                continue
    if removed:
        logger.info("display-log prune removed %d old file(s)", removed)
    return removed


def sweep_temp(max_age_hours: int = 24) -> int:
    """Delete stale files under the temp root."""
    import time

    cutoff = time.time() - max_age_hours * 3600
    removed = 0
    root = temp_root()
    for path in root.rglob("*"):
        try:
            if path.is_file() and path.stat().st_mtime < cutoff:
                path.unlink(missing_ok=True)
                removed += 1
        except OSError as exc:
            logger.debug("temp sweep skipped %s: %s", path, exc)
    if removed:
        logger.info("temp sweep removed %d stale file(s)", removed)
    return removed


def app_root() -> Path:
    """The app's private root, resolved: Android has two spellings of it."""
    return data_root().parents[1].resolve()


def env_contract() -> dict[str, str]:
    """The env proot-distro must see before its first import."""
    root = app_root()
    contract = {
        "TERMUX_APP__PACKAGE_NAME": PACKAGE_NAME,
        "TERMUX__PREFIX": str(root / "files" / "usr"),
        "TERMUX__HOME": str(root / "files" / "home"),
        "XDG_DATA_HOME": str(xdg_data_home()),
        "XDG_CACHE_HOME": str(xdg_cache_home()),
        "PROOT_TMP_DIR": str(proot_tmp_dir()),
        "PD_FORCE_NO_COLORS": "1",
    }
    try:
        certifi = importlib.import_module("certifi")
        contract["SSL_CERT_FILE"] = certifi.where()
    except Exception as exc:
        logger.warning(
            "certifi unavailable; OCI layer pulls will not validate registry certificates: %r",
            exc,
        )
    # --shared-home needs this dir; creating files/usr would flip IS_TERMUX.
    try:
        Path(contract["TERMUX__HOME"]).mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        logger.debug("could not create the shared home dir: %r", exc)
    return contract

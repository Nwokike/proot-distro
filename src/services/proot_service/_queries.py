"""Read-only queries: containers, cache, storage, inspect, sessions."""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path

from core import storage_paths

from ._core import _imp
from ._desktop_apps import desktop_exec, terminal_command, terminal_launcher
from ._guard import ProotUnavailable

logger = logging.getLogger(__name__)


def _scan_tree(path: Path) -> tuple[int, int]:
    """(bytes, file count) in ONE scandir walk — os.walk + rglob walked twice."""
    total = count = 0
    stack = [Path(path)]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            total += entry.stat(follow_symlinks=False).st_size
                            count += 1
                    except OSError as exc:
                        logger.debug("size walk skipped %s: %r", entry.path, exc)
        except OSError as exc:
            logger.debug("size walk skipped %s: %r", current, exc)
    return total, count


def _tree_bytes(path: Path) -> int:
    return _scan_tree(path)[0]


def _container_rows() -> list[dict]:
    """Installed containers via upstream's paths + a host-side size walk."""
    paths = _imp("proot_distro.paths")

    containers_dir = storage_paths.containers_dir()
    rows: list[dict] = []
    for name in sorted(paths.installed_container_names()):
        image, arch = "", ""
        try:
            image, arch = paths.container_image_origin(name)
        except Exception as exc:
            logger.debug("image origin unavailable for %s: %r", name, exc)
        rows.append(
            {
                "name": name,
                "image": image,
                "arch": arch,
                "size_bytes": _tree_bytes(containers_dir / name),
            }
        )
    return rows


def list_containers() -> list[dict]:
    """Installed containers. Raises with the real reason — the controller
    surfaces it in the UI instead of showing a silently empty list."""
    return _container_rows()


def container_rootfs(container: str) -> Path:
    """Host-side rootfs path of an installed container."""
    return storage_paths.containers_dir() / container / "rootfs"


def container_users(container: str) -> list[dict]:
    """Accounts from the container's own /etc/passwd.

    This is the SAME file upstream's `--user` resolves against, so the shell
    options can only offer users that actually exist (device 2026-11-15:
    a free-text `-u kiri` died with "no user 'kiri' defined in /etc/passwd")."""
    passwd = container_rootfs(container) / "etc" / "passwd"
    users: list[dict] = []
    try:
        text = passwd.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        logger.debug("passwd unreadable for %s: %r", container, exc)
        return users
    for line in text.splitlines():
        fields = line.split(":")
        if len(fields) < 7 or not fields[0]:
            continue
        users.append(
            {
                "name": fields[0],
                "uid": fields[2],
                "gid": fields[3],
                "home": fields[5] or "/",
                "shell": fields[6] or "/bin/sh",
            }
        )
    return users


_ICON_SUFFIXES = {".png", ".svg", ".jpg", ".jpeg", ".webp"}
_ICON_SIZE = re.compile(r"(\d+)x(\d+)")


def _icon_score(path: Path) -> int:
    """Best icon for one name: scalable first, then the largest raster."""
    if path.suffix.lower() == ".svg":
        return 10000
    found = _ICON_SIZE.search(str(path).lower())
    return int(found.group(1)) if found else 0


_ICON_INDEX_CACHE: dict[tuple[str, int], dict[str, Path]] = {}
# Android BitmapFactory cannot decode SVG, so keep the best raster per name
# for the shortcut surface while the UI keeps the sharper scalable icon.
_ICON_RASTER_CACHE: dict[tuple[str, int], dict[str, Path]] = {}


def _icon_tree_stamp(rootfs: Path) -> int:
    """A recursive directory stamp: new icons land in nested theme folders."""
    stamp = 0
    for base in ("usr/share/icons", "usr/share/pixmaps"):
        folder = rootfs / base
        if not folder.is_dir():
            continue
        for dirpath, _dirnames, _filenames in os.walk(folder):
            try:
                stamp = max(stamp, Path(dirpath).stat().st_mtime_ns)
            except OSError:
                pass
    return stamp


def clear_icon_index(rootfs: Path | None = None) -> None:
    """Drop the in-process icon indexes after an app/container cache reset."""
    if rootfs is None:
        _ICON_INDEX_CACHE.clear()
        _ICON_RASTER_CACHE.clear()
        return
    prefix = str(rootfs)
    for cache in (_ICON_INDEX_CACHE, _ICON_RASTER_CACHE):
        for key in [key for key in cache if key[0] == prefix]:
            cache.pop(key, None)


def _icon_indexes(rootfs: Path) -> tuple[dict[str, Path], dict[str, Path]]:
    """(best icon, best raster) per name, in one walk over the icon dirs.

    The best icon may be SVG (the UI renders it); the raster map omits SVG so
    Android's BitmapFactory can always decode the shortcut icon when a raster
    variant of the same name exists."""
    cache_key = (str(rootfs), _icon_tree_stamp(rootfs))
    cached = _ICON_INDEX_CACHE.get(cache_key)
    cached_raster = _ICON_RASTER_CACHE.get(cache_key)
    if cached is not None and cached_raster is not None:
        return cached, cached_raster
    index: dict[str, Path] = {}
    raster: dict[str, Path] = {}
    for base in ("usr/share/icons", "usr/share/pixmaps"):
        folder = rootfs / base
        if not folder.is_dir():
            continue
        for dirpath, _dirnames, filenames in os.walk(folder):
            for name in filenames:
                path = Path(dirpath) / name
                if path.suffix.lower() not in _ICON_SUFFIXES:
                    continue
                name_key = path.stem.lower()
                current = index.get(name_key)
                if current is None or _icon_score(path) > _icon_score(current):
                    index[name_key] = path
                if path.suffix.lower() != ".svg":
                    current_raster = raster.get(name_key)
                    if current_raster is None or _icon_score(path) > _icon_score(current_raster):
                        raster[name_key] = path
    # An empty index must not stick: a later package install can add icons
    # without changing any directory this stamp saw earlier.
    if index:
        _ICON_INDEX_CACHE[cache_key] = index
        _ICON_RASTER_CACHE[cache_key] = raster
        for cache in (_ICON_INDEX_CACHE, _ICON_RASTER_CACHE):
            if len(cache) > 16:
                cache.pop(next(iter(cache)))
    return index, raster


def _icon_index(rootfs: Path) -> dict[str, Path]:
    """icon name -> best icon file (scalable allowed)."""
    return _icon_indexes(rootfs)[0]


def _icon_raster_index(rootfs: Path) -> dict[str, Path]:
    """icon name -> best BitmapFactory-decodable file (PNG/JPG/WebP)."""
    return _icon_indexes(rootfs)[1]


def _resolve_icon(rootfs: Path, reference: str, index: dict[str, Path]) -> str:
    """The host path of a .desktop Icon=, or "" when it has no usable file.

    Absolute paths and theme names both resolve inside the container rootfs
    only; a path escaping it (or a missing/unsupported file) falls back to the
    generic app icon in the UI."""
    reference = reference.strip().strip("\"'")
    if not reference:
        return ""
    candidate: Path | None = None
    if reference.startswith("/") or "/" in reference:
        candidate = rootfs / reference.lstrip("/")
    if candidate is None or not candidate.is_file():
        # Themed names can contain dots (org.xfce.thunar); Path.stem would
        # truncate them to org.xfce, so try the full name first.
        candidate = index.get(reference.lower()) or index.get(Path(reference).stem.lower())
    if candidate is None:
        return ""
    try:
        resolved = candidate.resolve()
        root = rootfs.resolve()
        if (
            not resolved.is_file()
            or resolved.suffix.lower() not in _ICON_SUFFIXES
            or not resolved.is_relative_to(root)
        ):
            return ""
    except OSError:
        return ""
    return str(resolved)


def guest_desktop_apps(container: str) -> list[dict]:
    """GUI applications registered in the container, read from its .desktop
    files on the host filesystem (no proot spawn).

    This is how Linux itself lists applications: `/usr/share/applications`
    plus `/usr/local/share/applications`. Only `Type=Application` entries with
    an `Exec=` are kept; hidden ones (`NoDisplay`/`Hidden`) are skipped.
    Exec quoting is preserved and field-code tokens are dropped;
    `Terminal=true` apps open in the container's terminal emulator. The
    `Icon=` is resolved to a real file inside the rootfs (PNG/SVG/JPEG/WebP);
    the UI falls back to its own icon when there is none."""
    rootfs = container_rootfs(container)
    index: dict[str, Path] = {}
    raster_index: dict[str, Path] = {}
    apps: dict[str, tuple[str, str, str]] = {}
    for base in ("usr/share/applications", "usr/local/share/applications"):
        folder = rootfs / base
        if not folder.is_dir():
            continue
        for entry in sorted(folder.glob("*.desktop")):
            try:
                text = entry.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            fields: dict[str, str] = {}
            in_main = False
            for line in text.splitlines():
                stripped = line.strip()
                if stripped.startswith("["):
                    in_main = stripped == "[Desktop Entry]"
                    continue
                if not in_main or "=" not in stripped:
                    continue
                key, _, value = stripped.partition("=")
                fields.setdefault(key.strip(), value.strip())
            if fields.get("Type") != "Application":
                continue
            if fields.get("NoDisplay", "").lower() == "true":
                continue
            if fields.get("Hidden", "").lower() == "true":
                continue
            exec_line = fields.get("Exec", "").strip()
            label = fields.get("Name", "").strip()
            if not exec_line or not label:
                continue
            icon_ref = fields.get("Icon", "").strip()
            cmd = desktop_exec(exec_line)
            if not cmd:
                continue
            if fields.get("Terminal", "").lower() == "true":
                terminal = terminal_launcher(rootfs)
                if terminal is None:
                    # No terminal emulator: a CLI app cannot show a window.
                    continue
                cmd = terminal_command(cmd, terminal)
            if icon_ref and not index:
                index, raster_index = _icon_indexes(rootfs)
            icon = _resolve_icon(rootfs, icon_ref, index) if icon_ref else ""
            icon_raster = _resolve_icon(rootfs, icon_ref, raster_index) if icon_ref else ""
            if icon_raster.lower().endswith(".svg"):
                # An absolute Icon= path can be an SVG even though the raster
                # index only holds decodable files.
                icon_raster = ""
            # The raw Exec line: whether --no-sandbox is added is decided at
            # launch by the per-row checkbox (owner ruling 2026-11-17), so the
            # user can turn it off for an app that does not accept the flag.
            apps.setdefault(label, (cmd, icon, icon_raster))
    return [
        {"label": label, "cmd": cmd, "icon": icon, "icon_raster": icon_raster}
        for label, (cmd, icon, icon_raster) in sorted(apps.items())
    ]


def search_images(query: str, limit: int = 25) -> list[dict]:
    """Docker Hub search — upstream's own normalized hits (plain dicts)."""
    docker_search = _imp("proot_distro.helpers.docker.search")

    results, _total = docker_search.search_images(query, limit)
    return [r for r in results if isinstance(r, dict)]


def cached_images() -> list[dict]:
    """Cached OCI images (host-side sizes) for the storage screen.

    Upstream's record (helpers/docker/cache.py) already carries the computed
    blob total in `size` — the old `full_path`/`id` keys do not exist in the
    record, and `path` is the manifest-cache JSON file, so walking it made
    every size read 0 (device audit 2026-11-13)."""
    cache = _imp("proot_distro.helpers.docker.cache")

    rows = []
    for image in cache.iter_cached_images():
        size = image.get("size") or 0
        if not size:
            try:
                path = image.get("path")
                if path and Path(path).is_dir():
                    size = _tree_bytes(Path(path))
            except Exception as exc:
                logger.debug("cached image size unavailable: %r", exc)
        rows.append(
            {
                "identifier": image.get("image_ref")
                or image.get("image_id")
                or image.get("key")
                or "?",
                "arch": image.get("arch", ""),
                "size_bytes": size,
            }
        )
    return rows


def storage_bytes() -> int:
    """Total footprint of containers AND the OCI cache — the OCI layers live in
    the CACHE root, so counting only the data root understated it badly (the
    UI label says "containers and cache")."""
    total = 0
    for root in (storage_paths.xdg_data_home(), storage_paths.xdg_cache_home()):
        try:
            total += _tree_bytes(root / "proot-distro")
        except OSError as exc:
            raise ProotUnavailable(f"storage size unavailable: {exc}") from exc
    return total


def storage_split() -> tuple[int, int]:
    """(data root bytes, cache root bytes) — the same two walks as
    storage_bytes, split so Settings can say where the space actually is."""
    try:
        data = _tree_bytes(storage_paths.xdg_data_home() / "proot-distro")
        cache = _tree_bytes(storage_paths.xdg_cache_home() / "proot-distro")
    except OSError as exc:
        raise ProotUnavailable(f"storage size unavailable: {exc}") from exc
    return data, cache


def _area(path) -> dict:
    p = Path(path)
    if not p.exists():
        return {"path": str(p), "bytes": 0, "count": 0}
    total, count = _scan_tree(p)
    return {"path": str(p), "bytes": total, "count": count}


def storage_detail() -> dict:
    """Every proot-distro area under the three Flet storage roots, with sizes.

    Layout (upstream appends `proot-distro` to the XDG roots; D-024 maps those
    onto FLET_APP_STORAGE_DATA/CACHE): data → containers/, locks/, sessions/;
    cache → oci_layers/, oci_manifests/, build_cache_index.json; temp → exports/.
    """
    data = storage_paths.xdg_data_home() / "proot-distro"
    cache = storage_paths.xdg_cache_home() / "proot-distro"
    temp = storage_paths.temp_root()
    build_index = cache / "build_cache_index.json"
    return {
        "roots": {
            "data": str(storage_paths.data_root()),
            "cache": str(storage_paths.cache_root()),
            "temp": str(temp),
        },
        "containers": _area(data / "containers"),
        "locks": _area(data / "locks"),
        "sessions": _area(data / "sessions"),
        "oci_layers": _area(cache / "oci_layers"),
        "oci_manifests": _area(cache / "oci_manifests"),
        "build_index": {
            "path": str(build_index),
            "bytes": build_index.stat().st_size if build_index.is_file() else 0,
            "count": 1 if build_index.is_file() else 0,
        },
        "temp_exports": _area(temp / "exports"),
        "busy_locks": busy_locks(),
    }


def busy_locks() -> list[str]:
    """Locks held by other processes — 'install in progress' states."""
    try:
        locking = _imp("proot_distro.locking")

        return [hint for _path, hint in locking.busy_locks()]
    except Exception:
        return []


def inspect_container(name: str) -> dict:
    """Inspect installed container: image origin, OCI config, guest /etc/os-release."""
    guestfile = _imp("proot_distro.guestfile")
    paths = _imp("proot_distro.paths")

    rootfs = paths.container_rootfs(name)
    origin_image, origin_arch = "", ""
    try:
        origin_image, origin_arch = paths.container_image_origin(name)
    except Exception as exc:
        logger.debug("image origin unavailable for %s: %r", name, exc)

    config = {}
    image_id = ""
    try:
        config = paths.container_image_config(name) or {}
    except Exception as exc:
        logger.debug("OCI config unavailable for %s: %r", name, exc)
    try:
        manifest = paths.read_container_manifest(name)
        cache_mod = _imp("proot_distro.helpers.docker.cache")
        image_id = cache_mod.manifest_config_digest(manifest.get("manifest") or {})
    except Exception as exc:
        logger.debug("image id unavailable for %s: %r", name, exc)

    os_release = {}
    try:
        raw = guestfile.read_guest_file(rootfs, "etc/os-release") or guestfile.read_guest_file(
            rootfs, "usr/lib/os-release"
        )
        if raw:
            for line in raw.splitlines():
                if "=" in line and not line.startswith("#"):
                    k, _, v = line.partition("=")
                    os_release[k.strip()] = v.strip().strip('"').strip("'")
    except Exception as exc:
        logger.debug("guest os-release unreadable for %s: %r", name, exc)

    return {
        "name": name,
        "image": origin_image,
        "arch": origin_arch,
        "image_id": image_id,
        "os_release": os_release,
        "config": config,
    }


def active_sessions() -> list[dict]:
    """Live sessions as upstream sees them (read-only; we never register)."""
    try:
        session = _imp("proot_distro.session")

        return [
            {
                "pid": record.get("pid"),
                "container": record.get("container"),
                "kind": record.get("kind"),
                "user": record.get("user"),
                "command": record.get("command"),
                "start_time": record.get("start_time"),
            }
            for record in session.active_sessions()
        ]
    except Exception:
        # Re-raise: the caller's "no running sessions" must not lie on failure.
        logger.warning("active_sessions failed", exc_info=True)
        raise

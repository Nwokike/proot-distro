"""Container Files Service — safe, rootfs-jailed filesystem operations.

Implements directory listing, breadcrumbs, file reading, uploads, downloads,
folder zipping, folder creation, and deletions for container filesystems.
Confined to `<storage_root>/containers/<container>/rootfs/`.
"""

from __future__ import annotations

import base64
import errno
import logging
import mimetypes
import os
import posixpath
import shutil
import zipfile
from collections.abc import Callable
from pathlib import Path

from core import storage_paths, tokens

logger = logging.getLogger(__name__)

_MAX_TEXT_BYTES = tokens.FILE_PREVIEW_MAX_BYTES  # 10 MB text preview bound (memory guard only)
# A preview sniffs this much before deciding "binary": enough for NUL bytes and
# UTF-8 validity without reading a large file twice.
_SNIFF_BYTES = 8192
_COPY_CHUNK = 1024 * 1024


def is_binary(data: bytes) -> bool:
    """True when a preview would be unreadable garbage.

    A NUL byte is the classic binary signal; otherwise the first bytes must
    decode as UTF-8. An executable or archive is described by its type and size
    instead of dumping bytes at the user (device feedback 2026-11-17)."""
    if b"\x00" in data:
        return True
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return True
    return False


def resolve_guest_path(container: str, guest_path: str = "/") -> tuple[Path, Path]:
    """Resolve guest POSIX path to host Path, preventing rootfs breakout.

    Returns (rootfs_path, host_target_path).
    Raises PermissionError if path resolves outside container rootfs.
    """
    rootfs = (storage_paths.containers_dir() / container / "rootfs").resolve()
    norm = posixpath.normpath(guest_path or "/")
    rel = norm.lstrip("/")
    host_target = (rootfs / rel).resolve()

    if not host_target.is_relative_to(rootfs):
        raise PermissionError(f"Security violation: path escapes container rootfs: {guest_path}")
    return rootfs, host_target


def list_container_dir(container: str, guest_path: str = "/") -> list[dict]:
    """List directory contents inside container rootfs.

    Returns list of dicts: name, path, is_dir, type, size, modified, mime_type.
    Directories are sorted first, then files alphabetically.
    """
    _rootfs, host_dir = resolve_guest_path(container, guest_path)
    if not host_dir.exists():
        raise FileNotFoundError(f"Path does not exist: {guest_path}")
    if not host_dir.is_dir():
        raise NotADirectoryError(f"Path is not a directory: {guest_path}")

    norm_guest = posixpath.normpath(guest_path or "/")
    results: list[dict] = []

    with os.scandir(host_dir) as it:
        for entry in it:
            try:
                is_dir = entry.is_dir(follow_symlinks=False)
                is_symlink = entry.is_symlink()
                st = entry.stat(follow_symlinks=False)

                entry_guest_path = posixpath.normpath(posixpath.join(norm_guest, entry.name))
                mime, _ = mimetypes.guess_type(entry.name)

                results.append(
                    {
                        "name": entry.name,
                        "path": entry_guest_path,
                        "is_dir": is_dir,
                        "type": "directory" if is_dir else "file",
                        "is_symlink": is_symlink,
                        "size": 0 if is_dir else st.st_size,
                        "modified": st.st_mtime,
                        "mime_type": mime
                        or ("inode/directory" if is_dir else "application/octet-stream"),
                    }
                )
            except OSError:
                continue

    results.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
    return results


def read_file_preview(container: str, guest_path: str) -> dict:
    """Read a preview of a file (text snippet or Base64 image)."""
    _, host_path = resolve_guest_path(container, guest_path)
    if not host_path.is_file():
        raise ValueError("Cannot read non-file")

    mime, _ = mimetypes.guess_type(host_path.name)
    mime = mime or "application/octet-stream"

    if mime.startswith("image/"):
        with open(host_path, "rb") as f:
            raw = f.read(tokens.FILE_PREVIEW_MAX_BYTES)
        return {
            "type": "image",
            "mime": mime,
            "base64": base64.b64encode(raw).decode("ascii"),
        }

    with open(host_path, "rb") as f:
        chunk = f.read(_MAX_TEXT_BYTES + 1)
    if is_binary(chunk[:_SNIFF_BYTES]):
        # Binary data is not shown as text: the dialog names the type and size
        # and still offers Run / Display / Terminal.
        return {
            "type": "binary",
            "mime": mime,
            "size": host_path.stat().st_size,
            "content": "",
        }
    is_truncated = len(chunk) > _MAX_TEXT_BYTES
    content = chunk[:_MAX_TEXT_BYTES].decode("utf-8", errors="replace")
    if is_truncated:
        content += (
            f"\n... [Preview truncated: file exceeds {_MAX_TEXT_BYTES // (1024 * 1024)} MB] ..."
        )

    return {
        "type": "text",
        "mime": mime,
        "content": content,
    }


def create_folder(container: str, guest_dir: str, folder_name: str) -> None:
    """Create a new directory inside container rootfs."""
    clean = folder_name.strip().strip("/")
    if not clean or "/" in clean or "\\" in clean:
        raise ValueError("Invalid directory name")
    new_guest_path = posixpath.normpath(posixpath.join(guest_dir, clean))
    _, host_path = resolve_guest_path(container, new_guest_path)
    os.makedirs(host_path, exist_ok=False)


def delete_items(container: str, guest_paths: list[str]) -> list[str]:
    """Delete files or folders from container rootfs. Returns list of errors if any."""
    errors: list[str] = []
    for g_path in guest_paths:
        try:
            _, host_path = resolve_guest_path(container, g_path)
            if host_path.is_symlink() or host_path.is_file():
                os.unlink(host_path)
            elif host_path.is_dir():
                shutil.rmtree(host_path)
        except Exception as ex:
            errors.append(f"{posixpath.basename(g_path)}: {ex}")
    return errors


def zip_folder(container: str, guest_dir_path: str, dest_zip_path: str) -> None:
    """Archive a directory inside the container into a local zip file safely."""
    _, host_dir = resolve_guest_path(container, guest_dir_path)
    os.makedirs(os.path.dirname(dest_zip_path), exist_ok=True)

    with zipfile.ZipFile(dest_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(host_dir, followlinks=False):
            for file in files:
                full_path = os.path.join(root, file)
                rel_path = os.path.relpath(full_path, host_dir)
                try:
                    # Only archive regular files; skip broken symlinks/sockets/fifos
                    if os.path.isfile(full_path) and not os.path.islink(full_path):
                        zf.write(full_path, arcname=rel_path)
                except OSError as exc:
                    logger.debug("Skipping unreadable file during zip: %s (%s)", full_path, exc)


def _safe_child_name(name: str) -> str:
    if not name or name in (".", "..") or "/" in name or "\\" in name or "\0" in name:
        raise ValueError(f"invalid file name: {name!r}")
    return name


def _open_for_write(target: Path):
    """Open a destination leaf without following a symlink at that leaf.

    ``resolve_guest_path`` confines the directory, but the last component is
    appended afterwards: a container can hold ``docs/loot -> /etc/hosts`` and
    an ordinary open would write through it, outside the rootfs. ``O_NOFOLLOW``
    refuses only the leaf symlink; symlinked parents were already resolved and
    checked by ``resolve_guest_path``."""
    if getattr(os, "O_NOFOLLOW", 0):
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW
        try:
            fd = os.open(target, flags, 0o644)
        except OSError as exc:
            if exc.errno == errno.ELOOP or target.is_symlink():
                raise ValueError(f"refusing to write through a symlink: {target.name}") from exc
            raise
        return os.fdopen(fd, "wb")
    # Platforms without O_NOFOLLOW still get the explicit check.
    if target.is_symlink():
        raise ValueError(f"refusing to write through a symlink: {target.name}")
    return target.open("wb")


def write_file_bytes(container: str, guest_dir: str, filename: str, data: bytes) -> str:
    """Write binary data to a file inside the container."""
    _, host_dir = resolve_guest_path(container, guest_dir)
    target = host_dir / _safe_child_name(filename)
    with _open_for_write(target) as handle:
        handle.write(data)
    return str(target)


def copy_local_file_in(
    container: str,
    guest_dir: str,
    local_src_path: str,
    on_progress: Callable[[int, int], None] | None = None,
    filename: str | None = None,
) -> str:
    """Copy a host file into the container in bounded chunks.

    The picked file can be gigabytes; reading it into one ``bytes`` object is
    what made large uploads hang. ``on_progress(done, total)`` is called from
    the copying thread, and a failed copy removes the partial target instead of
    leaving a truncated file behind. ``filename`` keeps the display name the
    picker reported when the OS staged the file under a cache name."""
    _, host_dir = resolve_guest_path(container, guest_dir)
    src = Path(local_src_path)
    target = host_dir / _safe_child_name(filename or src.name)
    total = max(src.stat().st_size, 0)
    done = 0
    opened = False
    try:
        with src.open("rb") as reader, _open_for_write(target) as writer:
            opened = True
            while chunk := reader.read(_COPY_CHUNK):
                writer.write(chunk)
                done += len(chunk)
                if on_progress is not None:
                    on_progress(done, total)
        try:
            shutil.copystat(src, target)
        except OSError as exc:
            # A filesystem that rejects timestamps must not lose a completed
            # upload; the bytes are already in place.
            logger.debug("upload metadata copy skipped: %s", exc)
    except BaseException:
        # Only remove a target this call opened; a refused symlink must stay
        # untouched rather than being deleted as if it were a partial file.
        if opened:
            target.unlink(missing_ok=True)
        raise
    return str(target)

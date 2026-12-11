"""Stale package-manager locks left by an interrupted install.

A force-stop can kill the app while pacman/apt holds its database lock. The
lock file then survives, so every Retry fails with "unable to lock database"
even though nothing is running. Before a desktop install we look at the
container's own proot process tree:

- a manager started before this app process is an orphan from the killed run:
  terminate it, then remove the lock;
- a manager started after this app process belongs to a shell the user opened:
  leave it and the lock alone (the install already reports the conflict);
- no live manager: remove the known lock files.

The rootfs is app-private, so only this app's containers can appear here.
"""

from __future__ import annotations

import logging
import os
import signal
import time
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

_MANAGERS = frozenset({"pacman", "apt", "apt-get", "dpkg", "apk", "zypper", "dnf", "rpm"})

# Guest-relative lock paths. Only these package managers are handled; dnf and
# zypper use pid-file protocols that are not simple lock files.
_LOCKS = (
    "var/lib/pacman/db.lck",
    "var/lib/dpkg/lock-frontend",
    "var/lib/dpkg/lock",
    "var/lib/apt/lists/lock",
    "var/cache/apt/archives/lock",
    "lib/apk/db/lock",
)


@dataclass(frozen=True)
class _Proc:
    pid: int
    ppid: int
    starttime: int
    argv: tuple[str, ...]
    comm: str


def _read_proc(proc_root: Path) -> dict[int, _Proc]:
    procs: dict[int, _Proc] = {}
    try:
        folders = list(Path(proc_root).iterdir())
    except OSError:
        return procs
    for folder in folders:
        if not folder.name.isdigit():
            continue
        try:
            stat = (folder / "stat").read_text(encoding="utf-8", errors="replace")
            rparen = stat.rfind(")")
            fields = stat[rparen + 2 :].split()
            ppid = int(fields[1])
            starttime = int(fields[19])
            raw = (folder / "cmdline").read_bytes()
            argv = tuple(part.decode("utf-8", "replace") for part in raw.split(b"\0") if part)
            comm = (folder / "comm").read_text(encoding="utf-8", errors="replace").strip()
        except (OSError, ValueError, IndexError):
            continue
        procs[int(folder.name)] = _Proc(int(folder.name), ppid, starttime, argv, comm)
    return procs


def _manager(proc: _Proc) -> bool:
    names = {proc.comm}
    if proc.argv:
        names.add(os.path.basename(proc.argv[0]))
    return bool(names & _MANAGERS)


def _container_pids(procs: dict[int, _Proc], rootfs: Path) -> set[int]:
    """Every process in this container's proot tree (root + descendants)."""
    needles = {str(rootfs), str(rootfs.resolve())}
    roots = {
        proc.pid
        for proc in procs.values()
        if any(needle in " ".join(proc.argv) for needle in needles)
    }
    if not roots:
        return set()
    children: dict[int, list[int]] = defaultdict(list)
    for proc in procs.values():
        children[proc.ppid].append(proc.pid)
    found = set(roots)
    stack = list(roots)
    while stack:
        for child in children.get(stack.pop(), ()):
            if child not in found:
                found.add(child)
                stack.append(child)
    return found


def _self_starttime(proc_root: Path) -> int:
    try:
        stat = (Path(proc_root) / str(os.getpid()) / "stat").read_text(
            encoding="utf-8", errors="replace"
        )
        fields = stat[stat.rfind(")") + 2 :].split()
        return int(fields[19])
    except (OSError, ValueError, IndexError):
        return 0


def _terminate(pids: list[int]) -> None:
    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    time.sleep(0.4)
    for pid in pids:
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass


def _alive(pid: int) -> bool:
    try:
        stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
        if stat[stat.rfind(")") + 2 :].split()[0] == "Z":
            return False  # killed, waiting for its parent to reap it
    except (OSError, IndexError):
        pass
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def clear_stale(
    container: str,
    *,
    proc_root: Path | str = "/proc",
    rootfs: Path | None = None,
    self_starttime: int | None = None,
    terminate: Callable[[list[int]], None] | None = None,
) -> bool:
    """Clear locks a dead install left behind. Returns False when a live
    manager still holds them (the caller keeps the conflict message)."""
    from services.proot_service import container_rootfs

    root = Path(rootfs) if rootfs is not None else container_rootfs(container)
    proc_dir = Path(proc_root)
    procs = _read_proc(proc_dir)
    members = _container_pids(procs, root)
    managers = [proc for pid, proc in procs.items() if pid in members and _manager(proc)]
    if managers:
        started = self_starttime if self_starttime is not None else _self_starttime(proc_dir)
        orphans = [proc.pid for proc in managers if proc.starttime < started]
        live = [proc.pid for proc in managers if proc.starttime >= started]
        if live:
            return False
        if orphans:
            logger.info(
                "package locks: terminating orphan install tree in %s: %s",
                container,
                orphans,
            )
            (terminate or _terminate)(orphans)
            if any(_alive(pid) for pid in orphans):
                return False
    removed: list[str] = []
    for relative in _LOCKS:
        path = root / relative
        try:
            if path.is_file():
                path.unlink()
                removed.append(relative)
        except OSError as exc:
            logger.debug("package lock %s not removable: %r", path, exc)
    if removed:
        logger.info("package locks: removed stale %s in %s", ", ".join(removed), container)
    return True

"""Stale package-lock cleanup before a desktop install."""

from __future__ import annotations

from pathlib import Path

from services import package_locks


def _write_proc(
    proc: Path,
    pid: int,
    *,
    ppid: int,
    starttime: int,
    argv: list[str],
    comm: str,
) -> None:
    folder = proc / str(pid)
    folder.mkdir(parents=True)
    fields = ["S", str(ppid)] + ["0"] * 17 + [str(starttime)]
    (folder / "stat").write_text(f"{pid} ({comm}) " + " ".join(fields), encoding="utf-8")
    (folder / "cmdline").write_bytes(b"\0".join(part.encode() for part in argv) + b"\0")
    (folder / "comm").write_text(comm + "\n", encoding="utf-8")


def _lock(rootfs: Path) -> Path:
    lock = rootfs / "var/lib/pacman/db.lck"
    lock.parent.mkdir(parents=True)
    lock.write_text("")
    return lock


def test_orphan_manager_is_terminated_and_the_lock_removed(tmp_path):
    rootfs = tmp_path / "rootfs"
    lock = _lock(rootfs)
    proc = tmp_path / "proc"
    _write_proc(
        proc,
        900001,
        ppid=1,
        starttime=10,
        argv=["proot-distro", "login", "manjaro", f"--rootfs={rootfs}"],
        comm="python3",
    )
    _write_proc(proc, 900002, ppid=900001, starttime=20, argv=["pacman", "-Syu"], comm="pacman")
    killed: list[int] = []

    assert package_locks.clear_stale(
        "manjaro",
        proc_root=proc,
        rootfs=rootfs,
        self_starttime=100,
        terminate=killed.extend,
    )

    assert killed == [900002]
    assert not lock.exists()


def test_live_manager_keeps_the_lock(tmp_path):
    rootfs = tmp_path / "rootfs"
    lock = _lock(rootfs)
    proc = tmp_path / "proc"
    _write_proc(
        proc,
        900001,
        ppid=1,
        starttime=200,
        argv=["proot-distro", "login", "manjaro", f"--rootfs={rootfs}"],
        comm="python3",
    )
    _write_proc(proc, 900002, ppid=900001, starttime=210, argv=["pacman", "-Syu"], comm="pacman")

    assert not package_locks.clear_stale(
        "manjaro", proc_root=proc, rootfs=rootfs, self_starttime=100
    )
    assert lock.exists()


def test_no_manager_removes_the_stale_lock(tmp_path):
    rootfs = tmp_path / "rootfs"
    lock = _lock(rootfs)
    proc = tmp_path / "proc"
    _write_proc(
        proc,
        900001,
        ppid=1,
        starttime=10,
        argv=["proot-distro", "login", "manjaro", f"--rootfs={rootfs}"],
        comm="python3",
    )

    assert package_locks.clear_stale("manjaro", proc_root=proc, rootfs=rootfs, self_starttime=100)
    assert not lock.exists()


def test_a_non_manager_in_the_container_does_not_block_cleanup(tmp_path):
    rootfs = tmp_path / "rootfs"
    lock = _lock(rootfs)
    proc = tmp_path / "proc"
    _write_proc(
        proc,
        900001,
        ppid=1,
        starttime=10,
        argv=["proot-distro", "login", "manjaro", f"--rootfs={rootfs}"],
        comm="python3",
    )
    _write_proc(proc, 900002, ppid=900001, starttime=20, argv=["sh", "-lc", "htop"], comm="sh")
    killed: list[int] = []

    assert package_locks.clear_stale(
        "manjaro",
        proc_root=proc,
        rootfs=rootfs,
        self_starttime=100,
        terminate=killed.extend,
    )
    assert killed == []
    assert not lock.exists()

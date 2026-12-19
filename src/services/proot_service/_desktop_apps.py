"""Desktop-entry command expansion and guest path checks."""

from __future__ import annotations

import posixpath
import shlex
from pathlib import Path

from core import storage_paths

# (guest path, -e style): "string" takes one command string, "argv" takes program and arguments.
_TERMINALS = (
    ("/usr/bin/xfce4-terminal", "string"),
    ("/usr/bin/qterminal", "string"),
    ("/usr/bin/lxterminal", "string"),
    ("/usr/bin/xterm", "argv"),
    ("/usr/bin/konsole", "argv"),
    ("/usr/bin/urxvt", "argv"),
    ("/usr/bin/alacritty", "argv"),
)


def desktop_exec(exec_line: str) -> str:
    """Expand a .desktop Exec line into a shell-safe command."""
    try:
        tokens = shlex.split(exec_line, posix=True)
    except ValueError:
        tokens = exec_line.split()
    args: list[str] = []
    for part in tokens:
        if part.startswith("%") and part != "%%":
            continue
        args.append(part.replace("%%", "%"))
    return shlex.join(args) if args else ""


def terminal_launcher(rootfs: Path) -> tuple[str, str] | None:
    for guest_path, style in _TERMINALS:
        if (rootfs / guest_path.lstrip("/")).is_file():
            return guest_path, style
    return None


def terminal_command(command: str, terminal: tuple[str, str]) -> str:
    program, style = terminal
    if style == "string":
        return shlex.join([program, "-e", f"sh -c {shlex.quote(command)}"])
    return shlex.join([program, "-e", "sh", "-c", command])


def try_exec_exists(rootfs: Path, value: str) -> bool:
    """Return whether a TryExec value resolves inside the rootfs."""
    value = (value or "").strip().strip("\"'")
    if not value:
        return True
    value = value.split()[0]
    if value.startswith("/"):
        return (rootfs / value.lstrip("/")).is_file()
    return any(
        (rootfs / folder / value).is_file()
        for folder in ("usr/bin", "usr/local/bin", "bin", "usr/sbin", "sbin")
    )


def is_xfce_launcher(exec_line: str) -> bool:
    """Return True for XFCE exo-open launcher stubs that are not directly runnable here."""
    try:
        tokens = shlex.split(exec_line or "", posix=True)
    except ValueError:
        tokens = (exec_line or "").split()
    if not tokens:
        return False
    if tokens[0].rsplit("/", 1)[-1].lower() != "exo-open":
        return False
    try:
        index = tokens.index("--launch")
        category = tokens[index + 1].lower()
    except (ValueError, IndexError):
        return False
    return category in {"webbrowser", "mailreader", "filemanager", "terminalemulator"}


def only_show_in_blocked(fields: dict[str, str]) -> bool:
    """Return True for desktop entries restricted to specific desktop environments."""
    return bool(fields.get("OnlyShowIn", "").strip())


def guest_path_exists(container: str, guest_path: str) -> bool:
    """True when an absolute guest path exists inside the container rootfs."""
    if not guest_path.startswith("/"):
        return False
    normal = posixpath.normpath(guest_path)
    if normal.startswith(".."):
        return False
    rootfs = storage_paths.containers_dir() / container / "rootfs"
    return (rootfs / normal.lstrip("/")).exists()

"""Desktop-entry command expansion and guest path checks."""

from __future__ import annotations

import posixpath
import shlex
from pathlib import Path

from core import storage_paths

# (guest path, -e style): "string" takes one command string, "argv" takes the
# program and its arguments. x-terminal-emulator is deliberately absent: its
# target (and -e convention) differs per distro.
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
    """Expand a .desktop Exec line into a shell-safe command.

    Quotes and escaped spaces are preserved; the field-code tokens (%U, %F,
    %i, %c, %k, ...) are dropped exactly like the previous list did, so an app
    that already works keeps the same command. A malformed line falls back to
    a plain split rather than dropping the app."""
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


def guest_path_exists(container: str, guest_path: str) -> bool:
    """True when an absolute guest path exists inside the container rootfs."""
    if not guest_path.startswith("/"):
        return False
    normal = posixpath.normpath(guest_path)
    if normal.startswith(".."):
        return False
    rootfs = storage_paths.containers_dir() / container / "rootfs"
    return (rootfs / normal.lstrip("/")).exists()

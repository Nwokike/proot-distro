"""Linux user bootstrap for app-installed containers.

Package provisioning stays root. Interactive terminal/display sessions use a
real non-root user when one exists, because GUI apps are happier without
fake-root ownership. The user is created once per container, with sudo as a
backup admin path; root remains selectable everywhere.
"""

from __future__ import annotations

import asyncio
import logging
import re
import shlex

from core.state import state
from services import proot_service, session_service, user_accounts

logger = logging.getLogger(__name__)

_USERNAME_RE = re.compile(r"[a-z_][a-z0-9_-]{0,31}")

_SHELLS = ("/bin/bash", "/bin/sh", "/bin/ash", "/bin/dash")


def normalize_username(value: str | None) -> str:
    name = (value or "").strip()
    return name if _USERNAME_RE.fullmatch(name) else ""


def default_username() -> str:
    return normalize_username(getattr(state, "default_username", "") or "")


def container_default(container: str) -> str:
    mapping = getattr(state, "container_users", None) or {}
    return normalize_username(str(mapping.get(container) or "")) or default_username()


def user_exists(container: str, username: str) -> bool:
    return any(
        str(row.get("name") or "") == username for row in proot_service.container_users(container)
    )


def resolve_user(container: str, explicit: str | None = None) -> str:
    """Explicit user wins; else the recorded user if it still exists; else the
    global username if it exists; else root."""
    name = (explicit or "").strip()
    if name:
        return name
    candidate = container_default(container)
    if candidate and user_exists(container, candidate):
        return candidate
    global_name = default_username()
    if global_name and global_name != candidate and user_exists(container, global_name):
        return global_name
    return "root"


def _shell_for(rootfs) -> str:
    for shell in _SHELLS:
        path = rootfs / shell.lstrip("/")
        if path.is_file():
            return shell
    return "/bin/sh"


def available_shells(container: str) -> list[str]:
    rootfs = proot_service.container_rootfs(container)
    return [shell for shell in _SHELLS if (rootfs / shell.lstrip("/")).is_file()]


async def set_login_shell(container: str, username: str, shell: str) -> dict:
    """Repair the chosen user's /etc/passwd shell (standard usermod)."""
    name = normalize_username(username)
    shell = (shell or "").strip()
    if not name:
        return {"ok": False, "reason": "choose a Linux user first"}
    rootfs = proot_service.container_rootfs(container)
    if not shell.startswith("/") or not (rootfs / shell.lstrip("/")).is_file():
        return {"ok": False, "reason": f"{shell or 'that shell'} is not installed in {container}"}
    script = (
        f"if command -v usermod >/dev/null 2>&1; then "
        f"usermod -s {shlex.quote(shell)} {shlex.quote(name)}; "
        f"elif command -v chsh >/dev/null 2>&1; then "
        f"chsh -s {shlex.quote(shell)} {shlex.quote(name)}; "
        f"else echo 'no usermod or chsh in this container' >&2; exit 3; fi"
    )
    result = await asyncio.to_thread(
        session_service.command_capture,
        container,
        ["/bin/sh", "-lc", script],
        timeout=None,
    )
    if not result.get("ok"):
        output = str(result.get("output") or "").strip()
        return {
            "ok": False,
            "reason": output.splitlines()[-1][:200] if output else "could not change the shell",
        }
    return {"ok": True, "shell": shell}


async def apply_shell_option(container: str, options: dict) -> str | None:
    """Apply an options-dialog shell choice before login; None when it worked."""
    shell = str(options.pop("shell", "") or "").strip()
    if not shell:
        return None
    user = str(options.get("user") or "root")
    fixed = await set_login_shell(container, user, shell)
    return None if fixed.get("ok") else str(fixed.get("reason") or "could not set the login shell")


async def set_password(container: str, username: str, password: str | None = None) -> dict:
    """Set the user's optional Linux password and sudo mode.

    A non-empty password makes sudo ask for it. An empty password keeps the
    account passwordless and configures NOPASSWD sudo. The password is used
    once and never stored by the app."""
    name = normalize_username(username)
    if not name or name == "root":
        return {
            "ok": False,
            "reason": "root already has full access; its password is not managed here. "
            "Choose a Linux user, or create one.",
        }
    rootfs = proot_service.container_rootfs(container)
    if not (rootfs / "etc/passwd").is_file() or not user_exists(container, name):
        return {"ok": False, "reason": f"{name} does not exist in {container}"}
    password = password or ""
    if "\n" in password:
        return {"ok": False, "reason": "the password cannot contain a newline"}
    script = user_accounts.password_script(name, password)
    result = await asyncio.to_thread(
        session_service.command_capture,
        container,
        ["/bin/sh", "-lc", script],
        timeout=None,
    )
    if not result.get("ok"):
        output = str(result.get("output") or "").strip()
        return {
            "ok": False,
            "reason": output.splitlines()[-1][:200] if output else "could not set the password",
        }
    return {"ok": True, "password": bool(password)}


def _bootstrap_script(username: str, shell: str) -> str:
    """The account bootstrap script (kept here for existing callers/tests)."""
    return user_accounts.bootstrap_script(username, shell)


async def ensure_user(container: str, username: str | None = None) -> dict:
    """Create/repair the Linux user in `container`; package installs stay root."""
    name = normalize_username(username) or container_default(container)
    if not name:
        return {"ok": False, "user": "", "reason": "no Linux username is configured"}
    if name == "root":
        return {"ok": True, "user": "root", "sudo": True, "created": False}
    rootfs = proot_service.container_rootfs(container)
    if not rootfs.is_dir():
        return {"ok": False, "user": name, "reason": "the container rootfs is missing"}
    existed = user_exists(container, name)
    shell = _shell_for(rootfs)
    script = _bootstrap_script(name, shell)
    logger.info("%s Linux user %s in %s", "repairing" if existed else "creating", name, container)
    result = await asyncio.to_thread(
        session_service.command_capture,
        container,
        ["/bin/sh", "-lc", script],
        timeout=None,
    )
    output = str(result.get("output") or "")
    if not result.get("ok") or not user_exists(container, name):
        reason = output.strip().splitlines()[-1][:200] if output.strip() else "user creation failed"
        logger.warning("Linux user creation failed in %s: %s", container, reason)
        return {"ok": False, "user": name, "reason": reason}
    return {
        "ok": True,
        "user": name,
        "sudo": "PROOT_SUDO=1" in output,
        "created": not existed,
        "shell": shell,
    }

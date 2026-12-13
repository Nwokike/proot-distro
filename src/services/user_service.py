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
from services import proot_service, session_service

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
        return {"ok": False, "reason": "choose a named Linux user first"}
    rootfs = proot_service.container_rootfs(container)
    if not (rootfs / "etc/passwd").is_file() or not user_exists(container, name):
        return {"ok": False, "reason": f"{name} does not exist in {container}"}
    password = password or ""
    if "\n" in password:
        return {"ok": False, "reason": "the password cannot contain a newline"}
    if password:
        script = (
            "if ! command -v chpasswd >/dev/null 2>&1; then "
            "if command -v apt-get >/dev/null 2>&1; then apt-get install -y passwd >/dev/null 2>&1 || true; "
            "elif command -v dnf >/dev/null 2>&1; then dnf install -y shadow-utils >/dev/null 2>&1 || true; "
            "elif command -v pacman >/dev/null 2>&1; then pacman -S --noconfirm shadow >/dev/null 2>&1 || true; "
            "elif command -v zypper >/dev/null 2>&1; then zypper --non-interactive install shadow >/dev/null 2>&1 || true; "
            "elif command -v apk >/dev/null 2>&1; then apk add shadow >/dev/null 2>&1 || true; "
            "elif command -v xbps-install >/dev/null 2>&1; then xbps-install -Sy shadow >/dev/null 2>&1 || true; "
            "fi; fi; "
            f"printf '%s:%s\\n' {shlex.quote(name)} {shlex.quote(password)} | chpasswd && "
            f"mkdir -p /etc/sudoers.d && "
            f"printf '%s ALL=(ALL) ALL\\n' {shlex.quote(name)} "
            f"> /etc/sudoers.d/90-prootdistro && chmod 0440 /etc/sudoers.d/90-prootdistro"
        )
    else:
        script = (
            f"mkdir -p /etc/sudoers.d && "
            f"printf '%s ALL=(ALL) NOPASSWD:ALL\\n' {shlex.quote(name)} "
            f"> /etc/sudoers.d/90-prootdistro && chmod 0440 /etc/sudoers.d/90-prootdistro"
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
            "reason": output.splitlines()[-1][:200] if output else "could not set the password",
        }
    return {"ok": True, "password": bool(password)}


def _bootstrap_script(username: str, shell: str) -> str:
    user = shlex.quote(username)
    shell_q = shlex.quote(shell)
    return f"""set -e
USER_NAME={user}
SHELL_PATH={shell_q}
if ! id "$USER_NAME" >/dev/null 2>&1; then
  CREATED=0
  if command -v useradd >/dev/null 2>&1; then
    if useradd -m -U -s "$SHELL_PATH" "$USER_NAME" 2>/dev/null; then
      CREATED=1
    elif useradd -m -s "$SHELL_PATH" "$USER_NAME" 2>/dev/null; then
      CREATED=1
    fi
  elif command -v adduser >/dev/null 2>&1; then
    if adduser -D -h "/home/$USER_NAME" -s "$SHELL_PATH" "$USER_NAME" 2>/dev/null; then
      CREATED=1
    elif adduser -h "/home/$USER_NAME" -s "$SHELL_PATH" "$USER_NAME" 2>/dev/null; then
      CREATED=1
    fi
  fi
  if [ "$CREATED" -eq 0 ] || ! id "$USER_NAME" >/dev/null 2>&1; then
    # Minimal images (Void) ship no useradd/adduser. Write the standard
    # passwd/group entries directly, then create the home.
    USER_ID=1000
    while grep -q ":$USER_ID:" /etc/passwd /etc/group 2>/dev/null; do
      USER_ID=$((USER_ID + 1))
    done
    GROUP_ID=$USER_ID
    grep -q "^$USER_NAME:" /etc/group 2>/dev/null \\
      || echo "$USER_NAME:x:$GROUP_ID:" >> /etc/group
    grep -q "^$USER_NAME:" /etc/passwd 2>/dev/null \\
      || echo "$USER_NAME:x:$USER_ID:$GROUP_ID::/home/$USER_NAME:$SHELL_PATH" >> /etc/passwd
    if [ -f /etc/shadow ] && ! grep -q "^$USER_NAME:" /etc/shadow 2>/dev/null; then
      echo "$USER_NAME:!:0:99999:7:::" >> /etc/shadow
    fi
    mkdir -p "/home/$USER_NAME"
    if [ -d /etc/skel ]; then
      cp -a /etc/skel/. "/home/$USER_NAME/" 2>/dev/null || true
    fi
    chown -R "$USER_ID:$GROUP_ID" "/home/$USER_NAME" 2>/dev/null || true
  fi
fi
if ! command -v sudo >/dev/null 2>&1; then
  if command -v apt-get >/dev/null 2>&1; then
    apt-get update -qq >/dev/null 2>&1 || true
    apt-get install -y --no-install-recommends sudo >/dev/null 2>&1 || true
  elif command -v dnf >/dev/null 2>&1; then
    dnf install -y sudo >/dev/null 2>&1 || true
  elif command -v pacman >/dev/null 2>&1; then
    pacman -Sy --noconfirm sudo >/dev/null 2>&1 || true
  elif command -v zypper >/dev/null 2>&1; then
    zypper --non-interactive install sudo >/dev/null 2>&1 || true
  elif command -v apk >/dev/null 2>&1; then
    apk add sudo >/dev/null 2>&1 || true
  elif command -v xbps-install >/dev/null 2>&1; then
    xbps-install -Sy sudo >/dev/null 2>&1 || true
  fi
fi
for group in sudo wheel; do
  if grep -q "^$group:" /etc/group 2>/dev/null; then
    usermod -aG "$group" "$USER_NAME" 2>/dev/null \\
      || addgroup "$USER_NAME" "$group" 2>/dev/null || true
  fi
done
if command -v sudo >/dev/null 2>&1; then
  mkdir -p /etc/sudoers.d
  SUDOERS=/etc/sudoers.d/90-prootdistro
  if [ ! -f "$SUDOERS" ]; then
    printf '%s ALL=(ALL) NOPASSWD:ALL\\n' "$USER_NAME" > "$SUDOERS"
  elif ! grep -q "^$USER_NAME " "$SUDOERS"; then
    printf '%s ALL=(ALL) NOPASSWD:ALL\\n' "$USER_NAME" >> "$SUDOERS"
  fi
  chmod 0440 "$SUDOERS"
  [ -f /etc/sudo.conf ] && chown root:root /etc/sudo.conf 2>/dev/null || true
  echo "PROOT_SUDO=1"
else
  echo "PROOT_SUDO=0"
fi
id "$USER_NAME"
"""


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

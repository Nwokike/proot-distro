"""Container accounts read from the guest's own /etc/passwd."""

from __future__ import annotations

import logging

from core import storage_paths

logger = logging.getLogger(__name__)


def container_users(container: str) -> list[dict]:
    """Accounts from the container's own /etc/passwd.

    This is the SAME file upstream's `--user` resolves against, so the shell
    options can only offer users that actually exist (device 2026-11-15:
    a free-text `-u kiri` died with "no user 'kiri' defined in /etc/passwd")."""
    passwd = storage_paths.containers_dir() / container / "rootfs" / "etc" / "passwd"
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

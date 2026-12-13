"""Linux user actions: default username, per-container user, cleanup."""

from __future__ import annotations

import json
import logging

from core.constants import PREF_CONTAINER_USERS, PREF_DEFAULT_USERNAME
from core.state import state

logger = logging.getLogger(__name__)


class UserActionsMixin:
    async def set_default_username(self, username: str) -> bool:
        """Remember the Linux username used for new containers."""
        from services import user_service

        name = user_service.normalize_username(username)
        if not name:
            self.show_snack(
                "Linux usernames must start with a lowercase letter or _ and use only "
                "lowercase letters, digits, _ and - (max 32)."
            )
            return False
        state.default_username = name
        prefs = getattr(self, "prefs", None)
        if prefs is not None:
            try:
                await prefs.set(PREF_DEFAULT_USERNAME, name)
            except Exception as exc:
                logger.debug("default username persist failed: %s", exc)
        return True

    async def create_linux_user(self, container: str, username: str | None = None) -> dict:
        """Create/repair the default Linux user in this container (root bootstrap)."""
        from services import user_service

        self.show_snack(f"creating the Linux user in {container}…")
        result = await user_service.ensure_user(container, username)
        if not result.get("ok"):
            logger.warning(
                "Linux user creation failed in %s: %s",
                container,
                result.get("reason") or "unknown error",
            )
            self.show_snack(
                f"could not create the Linux user: {result.get('reason') or 'unknown error'}"
            )
            return result
        name = str(result.get("user") or "")
        if result.get("sudo") is False:
            self.show_snack(
                f"{name} is ready, but sudo is not available in {container}; "
                "the root shell still works."
            )
        if name and name != "root":
            mapping = dict(getattr(state, "container_users", None) or {})
            mapping[container] = name
            state.container_users = mapping
            prefs = getattr(self, "prefs", None)
            if prefs is not None:
                try:
                    await prefs.set(PREF_CONTAINER_USERS, json.dumps(mapping))
                except Exception as exc:
                    logger.debug("container user persist failed: %s", exc)
        self.show_snack(f"{name or 'Linux user'} is ready in {container}")
        return result

    async def set_container_user(self, container: str, username: str) -> None:
        """Set the container's default login user (root or an existing passwd user)."""
        from services import user_service

        name = (username or "").strip()
        if name != "root" and not user_service.user_exists(container, name):
            self.show_snack(f"{name or 'that user'} does not exist in {container}")
            return
        mapping = dict(getattr(state, "container_users", None) or {})
        mapping[container] = name
        state.container_users = mapping
        prefs = getattr(self, "prefs", None)
        if prefs is not None:
            try:
                await prefs.set(PREF_CONTAINER_USERS, json.dumps(mapping))
            except Exception as exc:
                logger.debug("container user persist failed: %s", exc)

    async def set_linux_password(
        self, container: str, username: str | None = None, password: str = ""
    ) -> None:
        """Set an optional Linux password; blank keeps passwordless sudo."""
        from services import user_service

        name = (username or "").strip() or user_service.container_default(container)
        result = await user_service.set_password(container, name, password)
        if not result.get("ok"):
            self.show_snack(str(result.get("reason") or "could not set the password"))
            return
        self.show_snack(
            f"password set for {name}; sudo now asks for it"
            if result.get("password")
            else f"passwordless sudo kept for {name}"
        )

    async def forget_container_user(self, container: str) -> None:
        mapping = dict(getattr(state, "container_users", None) or {})
        if mapping.pop(container, None) is not None:
            state.container_users = mapping
            prefs = getattr(self, "prefs", None)
            if prefs is not None:
                try:
                    await prefs.set(PREF_CONTAINER_USERS, json.dumps(mapping))
                except Exception as exc:
                    logger.debug("container user cleanup failed: %s", exc)

    async def move_container_user(self, old: str, new: str) -> None:
        mapping = dict(getattr(state, "container_users", None) or {})
        if old in mapping:
            mapping[new] = mapping.pop(old)
            state.container_users = mapping
            prefs = getattr(self, "prefs", None)
            if prefs is not None:
                try:
                    await prefs.set(PREF_CONTAINER_USERS, json.dumps(mapping))
                except Exception as exc:
                    logger.debug("container user rename failed: %s", exc)

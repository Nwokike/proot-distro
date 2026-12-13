"""Restore persisted app preferences into the observable state."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re

from core import theme
from core.constants import (
    PREF_APP_PRESETS,
    PREF_CONTAINER_USERS,
    PREF_DEFAULT_USERNAME,
    PREF_DESKTOP_RECIPES,
    PREF_DESKTOP_SELECTION,
    PREF_DISPLAY_SETTINGS,
    PREF_DOCKER_TOKEN,
    PREF_ENV_DEFAULTS,
    PREF_ENV_REMOVED,
    PREF_TERMINAL_SETTINGS,
    PREF_THEME_MODE,
)
from core.state import DEFAULT_TERMINAL_SETTINGS, merge_display_settings, state
from services import compat_env

logger = logging.getLogger(__name__)


class PrefsStateMixin:
    async def _restore_prefs(self) -> None:
        if self.prefs is None:
            return
        # One bridge round-trip instead of three sequential ones on the splash path.
        mode, token, saved_settings = await asyncio.gather(
            self.prefs.get(PREF_THEME_MODE),
            self.prefs.get(PREF_DOCKER_TOKEN),
            self.prefs.get(PREF_DISPLAY_SETTINGS),
        )
        if isinstance(mode, str) and mode in ("system", "light", "dark"):
            state.theme_mode = mode
            theme.apply_theme_mode(self.page, mode)
        if isinstance(token, str):
            if token and ":" not in token:
                # A bare PAT saved by an older build would break even anonymous
                # pulls (upstream needs user:token) — never apply it.
                logger.warning("ignoring a malformed persisted Docker credential")
                state.docker_token = ""
                os.environ.pop("PD_DOCKER_AUTH", None)
            else:
                state.docker_token = token
                if token:
                    os.environ["PD_DOCKER_AUTH"] = token
                else:
                    os.environ.pop("PD_DOCKER_AUTH", None)
        saved_terminal = await self.prefs.get(PREF_TERMINAL_SETTINGS)
        state.terminal_settings = dict(DEFAULT_TERMINAL_SETTINGS)
        if isinstance(saved_terminal, str) and saved_terminal:
            try:
                loaded_terminal = json.loads(saved_terminal)
                if isinstance(loaded_terminal, dict):
                    state.terminal_settings.update(loaded_terminal)
            except (TypeError, ValueError):
                logger.debug("saved terminal_settings unparseable, keeping defaults")

        saved_env = await self.prefs.get(PREF_ENV_DEFAULTS)
        state.env_defaults = {}
        if isinstance(saved_env, str) and saved_env:
            try:
                loaded_env = json.loads(saved_env)
                if isinstance(loaded_env, dict):
                    state.env_defaults = {
                        str(k): str(v) for k, v in loaded_env.items() if str(k).strip()
                    }
            except (TypeError, ValueError):
                logger.debug("saved env_defaults unparseable, keeping empty")

        saved_removed = await self.prefs.get(PREF_ENV_REMOVED)
        state.env_removed = []
        if isinstance(saved_removed, str) and saved_removed:
            try:
                loaded_removed = json.loads(saved_removed)
                if isinstance(loaded_removed, list):
                    state.env_removed = [str(key) for key in loaded_removed if str(key).strip()]
            except (TypeError, ValueError):
                logger.debug("saved env_removed unparseable, keeping empty")
        compat_env.configure(state.env_defaults, state.env_removed)

        saved_user = await self.prefs.get(PREF_DEFAULT_USERNAME)
        state.default_username = str(saved_user or "").strip()
        saved_users = await self.prefs.get(PREF_CONTAINER_USERS)
        state.container_users = {}
        if isinstance(saved_users, str) and saved_users:
            try:
                loaded_users = json.loads(saved_users)
                if isinstance(loaded_users, dict):
                    state.container_users = {
                        str(key): str(value)
                        for key, value in loaded_users.items()
                        if str(key).strip() and str(value).strip()
                    }
            except (TypeError, ValueError):
                logger.debug("saved container_users unparseable, keeping empty")

        saved_presets = await self.prefs.get(PREF_APP_PRESETS)
        state.app_presets = []
        if isinstance(saved_presets, str) and saved_presets:
            try:
                loaded_presets = json.loads(saved_presets)
                if isinstance(loaded_presets, list):
                    state.app_presets = [
                        item
                        for item in loaded_presets
                        if isinstance(item, dict) and str(item.get("cmd", "")).strip()
                    ]
            except (TypeError, ValueError):
                logger.debug("saved app_presets unparseable, keeping empty")

        saved_recipes = await self.prefs.get(PREF_DESKTOP_RECIPES)
        state.desktop_recipes = []
        if isinstance(saved_recipes, str) and saved_recipes:
            try:
                loaded_recipes = json.loads(saved_recipes)
                if isinstance(loaded_recipes, list):
                    state.desktop_recipes = [
                        item
                        for item in loaded_recipes
                        if isinstance(item, dict) and item.get("id") and item.get("start_command")
                    ]
            except (TypeError, ValueError):
                logger.debug("saved desktop_recipes unparseable, keeping empty")

        saved_selection = await self.prefs.get(PREF_DESKTOP_SELECTION)
        state.desktop_selection = {}
        if isinstance(saved_selection, str) and saved_selection:
            try:
                loaded_selection = json.loads(saved_selection)
                if isinstance(loaded_selection, dict):
                    state.desktop_selection = {
                        str(key): str(value) for key, value in loaded_selection.items() if value
                    }
            except (TypeError, ValueError):
                logger.debug("saved desktop_selection unparseable, keeping empty")

        if isinstance(saved_settings, str) and saved_settings:
            try:
                loaded = json.loads(saved_settings)
                if isinstance(loaded, dict) and loaded.get("resize") == "remote":
                    # "remote" was our old default and cropped the desktop on
                    # Android; treat it as the fit default unless re-chosen.
                    loaded["resize"] = "scale"
                if isinstance(loaded, dict):
                    state.display_settings = merge_display_settings(loaded)
            except (ValueError, TypeError):
                logger.debug("saved display_settings unparseable, keeping defaults")
        state.theme_revision += 1

    async def save_env_defaults(self, env: dict | None = None, removed: list | None = None) -> None:
        """Persist the guest-default environment the user edited.

        Built-ins are ordinary rows now: a changed value is an override, a
        missing built-in key is a tombstone, and both apply to every new shell
        and display. The app's own defaults stay in code, so a later update can
        still add new ones without freezing this user's copy."""
        cleaned: dict[str, str] = {}
        for key, value in (env if env is not None else state.env_defaults or {}).items():
            name = str(key).strip()
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
                cleaned[name] = str(value)
        removed_clean = sorted(
            {
                str(key)
                for key in (removed if removed is not None else state.env_removed or [])
                if str(key) in compat_env.PROOT_COMPAT_ENV
            }
        )
        # A tombstone wins: the dialog never sends both, but keep the model sane.
        for key in removed_clean:
            cleaned.pop(key, None)
        state.env_defaults = cleaned
        state.env_removed = removed_clean
        compat_env.configure(cleaned, removed_clean)
        prefs = getattr(self, "prefs", None)
        if prefs is None:
            return
        try:
            await prefs.set(PREF_ENV_DEFAULTS, json.dumps(cleaned))
            await prefs.set(PREF_ENV_REMOVED, json.dumps(removed_clean))
        except Exception as exc:
            logger.debug("env defaults persist failed: %s", exc)

"""Restore persisted app preferences into the observable state."""

from __future__ import annotations

import asyncio
import json
import logging
import os

from core import theme
from core.constants import (
    PREF_APP_PRESETS,
    PREF_DESKTOP_RECIPES,
    PREF_DESKTOP_SELECTION,
    PREF_DISPLAY_SETTINGS,
    PREF_DOCKER_TOKEN,
    PREF_ENV_DEFAULTS,
    PREF_TERMINAL_SETTINGS,
    PREF_THEME_MODE,
)
from core.state import DEFAULT_TERMINAL_SETTINGS, merge_display_settings, state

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

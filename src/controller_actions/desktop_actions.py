"""Desktop recipe selection, custom recipes and register-only desktops."""

from __future__ import annotations

import json
import logging
import re

from core import probe_cache
from core.constants import PREF_DESKTOP_RECIPES, PREF_DESKTOP_SELECTION
from core.state import state
from services import desktop_catalog, proot_service

logger = logging.getLogger(__name__)

_SLUG = re.compile(r"[^a-z0-9_-]+")


class DesktopActionsMixin:
    def user_desktop_recipes(self) -> list[dict]:
        return [item for item in (state.desktop_recipes or []) if isinstance(item, dict)]

    def _selected_desktop_id(self, container: str) -> str:
        return str((state.desktop_selection or {}).get(container) or "")

    def _recipe_present(self, container: str, recipe) -> bool:
        """Return True when the recipe's detect file exists, or when it has no detect path."""
        if not recipe.detect_paths:
            return True
        try:
            rootfs = proot_service.container_rootfs(container)
        except Exception:
            return False
        return any((rootfs / path).is_file() for path in recipe.detect_paths)

    def desktop_recipe(self, container: str):
        """Return the selected or detected desktop recipe present in the container."""
        ids: list[str] = []
        selected = self._selected_desktop_id(container)
        if selected:
            ids.append(selected)
        installed = str(self._display_caps(container).get("desktop_id") or "")
        if installed and installed not in ids:
            ids.append(installed)
        for recipe_id in ids:
            recipe = desktop_catalog.BY_ID.get(recipe_id)
            if recipe is None:
                for item in self.user_desktop_recipes():
                    if str(item.get("id")) == recipe_id:
                        try:
                            recipe = desktop_catalog.from_user(item)
                        except (TypeError, ValueError):
                            logger.debug("invalid desktop recipe %s", recipe_id)
            if recipe is not None and self._recipe_present(container, recipe):
                return recipe
        # A saved recipe may include a detect path for manually installed desktops.
        try:
            rootfs = proot_service.container_rootfs(container)
        except Exception:
            return None
        return desktop_catalog.detect_user_recipe(rootfs, self.user_desktop_recipes())

    async def save_desktop_recipe(self, recipe: dict | None = None) -> str:
        data = dict(recipe or {})
        label = str(data.get("label") or data.get("name") or "").strip()
        start_command = str(data.get("start_command") or "").strip()
        if not start_command:
            self.show_snack("a desktop needs a start command")
            return ""
        if not label:
            label = start_command.split()[0].rsplit("/", 1)[-1] or "Custom desktop"
        recipe_id = str(data.get("id") or "").strip().lower()
        if not recipe_id:
            recipe_id = "user-" + _SLUG.sub("-", label.lower()).strip("-")[:32]
        if recipe_id in desktop_catalog.BY_ID:
            recipe_id = f"user-{recipe_id}"
        install_script = str(data.get("install_script") or "").strip()
        entry = {
            "id": recipe_id,
            "label": label[:60],
            "start_command": start_command,
            "install_script": install_script,
            "detect_path": str(data.get("detect_path") or "").strip().lstrip("/"),
            "install_mode": "register" if not install_script else "script",
            "source": "user",
        }
        current = [item for item in self.user_desktop_recipes() if str(item.get("id")) != recipe_id]
        current.append(entry)
        state.desktop_recipes = current
        prefs = getattr(self, "prefs", None)
        if prefs is not None:
            try:
                await prefs.set(PREF_DESKTOP_RECIPES, json.dumps(current))
            except Exception as exc:
                logger.debug("desktop recipes persist failed: %s", exc)
        return recipe_id

    async def delete_desktop_recipe(self, recipe_id: str) -> None:
        current = [
            item for item in self.user_desktop_recipes() if str(item.get("id")) != str(recipe_id)
        ]
        state.desktop_recipes = current
        affected = [
            container
            for container, value in (state.desktop_selection or {}).items()
            if value == str(recipe_id)
        ]
        # Also clear containers whose overlaid caps still reference this recipe.
        for container, caps in (state.display_support or {}).items():
            if (
                container not in affected
                and isinstance(caps, dict)
                and str(caps.get("desktop_id") or "") == str(recipe_id)
            ):
                affected.append(container)
        selection = {
            key: value
            for key, value in (state.desktop_selection or {}).items()
            if value != str(recipe_id)
        }
        state.desktop_selection = selection
        # Drop cached caps so the next render re-probes the container.
        for container in affected:
            probe_cache.drop("caps", container)
        if affected:
            state.display_support = {
                key: value
                for key, value in (state.display_support or {}).items()
                if key not in affected
            }
        prefs = getattr(self, "prefs", None)
        if prefs is not None:
            try:
                await prefs.set(PREF_DESKTOP_RECIPES, json.dumps(current))
                await prefs.set(PREF_DESKTOP_SELECTION, json.dumps(selection))
            except Exception as exc:
                logger.debug("desktop recipe delete persist failed: %s", exc)
        self.show_snack("desktop removed")

    async def _save_desktop_selection(self) -> None:
        prefs = getattr(self, "prefs", None)
        if prefs is None:
            return
        try:
            await prefs.set(PREF_DESKTOP_SELECTION, json.dumps(state.desktop_selection or {}))
        except Exception as exc:
            logger.debug("desktop selection persist failed: %s", exc)

    async def _select_desktop(self, container: str, recipe_id: str) -> None:
        selection = dict(state.desktop_selection or {})
        selection[container] = recipe_id
        state.desktop_selection = selection
        await self._save_desktop_selection()

    def _overlay_desktop_selection(self, container: str, caps: dict) -> dict:
        recipe = self.desktop_recipe(container)
        if recipe is None:
            return caps
        return {
            **caps,
            "has_desktop": True,
            "desktop": recipe.label,
            "desktop_id": recipe.id,
            "starter": recipe.start_command,
        }

    async def register_desktop(self, container: str, recipe: dict | None = None) -> None:
        data = dict(recipe or {})
        recipe_id = str(data.get("id") or "")
        if not recipe_id or str(data.get("source")) != "user":
            recipe_id = await self.save_desktop_recipe(data)
        if not recipe_id:
            return
        await self._select_desktop(container, recipe_id)
        from core import probe_cache

        probe_cache.drop("caps", container)
        await self.probe_display(container, force=True)
        label = str(data.get("label") or "Desktop")
        self.show_snack(f"{label} registered in {container}")

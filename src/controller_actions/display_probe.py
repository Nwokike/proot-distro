"""Container probing, guest ssh and the mic grant."""

from __future__ import annotations

import asyncio
import logging

from core import probe_cache
from core.state import state
from services import proot_service

from .display_common import _probing

logger = logging.getLogger(__name__)


class DisplayProbeMixin:
    async def probe_display(self, container: str, force: bool = False) -> None:
        """Probe and cache container display capabilities.

        Failures are not cached so the next probe can retry.
        """
        if state.display_support is None:
            state.display_support = {}
        if force:
            probe_cache.drop("caps", container)
            state.display_support = {
                key: value
                for key, value in (state.display_support or {}).items()
                if key != container
            }
        cached = state.display_support.get(container)
        if cached is not None and "error" not in cached and "desktops" in cached:
            state.display_support = {
                **(state.display_support or {}),
                container: self._overlay_desktop_selection(container, cached),
            }
            return
        if container in _probing:
            return
        disk = probe_cache.load("caps", container)
        if isinstance(disk, dict) and "error" not in disk and "desktops" in disk:
            disk = self._overlay_desktop_selection(container, disk)
            state.display_support = {**(state.display_support or {}), container: disk}
            return
        _probing.add(container)
        try:
            caps = await asyncio.to_thread(proot_service.guest_capabilities, container)
            caps = self._overlay_desktop_selection(container, caps)
        except Exception as exc:
            message = str(exc).strip().splitlines()[0][:200] or exc.__class__.__name__
            logger.warning("display probe failed for %s: %s", container, message)
            # Keep the failure visible; do not cache it so the next probe retries.
            state.display_support = {
                **(state.display_support or {}),
                container: {"error": message},
            }
            return
        finally:
            _probing.discard(container)
        probe_cache.store("caps", container, caps)
        # Reassign so observable state updates listeners.
        state.display_support = {**(state.display_support or {}), container: caps}
        await self.sync_shortcuts()

    async def _ensure_mic_permission(self) -> bool:
        """Ensure RECORD_AUDIO permission is granted before starting display audio."""
        recorder = getattr(self, "mic_recorder", None)
        if recorder is not None:
            try:
                return bool(await recorder.has_permission())
            except Exception as exc:
                logger.debug("mic permission check failed: %s", exc)
        try:
            from flet_x11.paths import _activity
            from jnius import autoclass

            activity = _activity()
            context = autoclass("android.content.Context")
            granted = activity.checkSelfPermission("android.permission.RECORD_AUDIO")
            return granted == context.PERMISSION_GRANTED
        except Exception as exc:
            logger.debug("mic permission fallback failed: %s", exc)
            return False

    def _display_caps(self, container: str) -> dict:
        return (state.display_support or {}).get(container) or {}

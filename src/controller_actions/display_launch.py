"""Close the app screen after a shortcut-launched display opens."""

from __future__ import annotations

import asyncio

_CLOSE_APP_DELAY_SEC = 0.6


class DisplayLaunchMixin:
    async def _close_app_if_requested(self) -> None:
        """Close the app screen after a shortcut-launched display is running."""
        if not getattr(self, "_close_after_display", False):
            return
        self._close_after_display = False
        await asyncio.sleep(_CLOSE_APP_DELAY_SEC)
        if not self.desk_manager.running():
            return
        from services import shortcut_service

        await asyncio.to_thread(shortcut_service.close_app_screen)

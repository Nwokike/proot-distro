"""Snack bars that can never strand the screen or render unreadable.

Uses floating SnackBar overlay pattern matching CollabShell / KTV Player standard:
appended directly to page.overlay so it never competes with or corrupts the
page._dialogs modal stack.
"""

from __future__ import annotations

import asyncio
import logging

import flet as ft

from core import theme, tokens

logger = logging.getLogger(__name__)


def show_snack(page: ft.Page | None, message: str) -> None:
    """Show a readable floating SnackBar on page.overlay."""
    if not message or page is None:
        return
    try:
        snack = ft.SnackBar(
            # theme.text() is paired with the surface palette in BOTH modes —
            # a hardcoded white made the toast unreadable in light mode.
            content=ft.Text(message, color=theme.text(), size=tokens.FONT_SM),
            bgcolor=theme.surface_alt(),
            behavior=ft.SnackBarBehavior.FLOATING,
            show_close_icon=True,
            dismiss_direction=ft.DismissDirection.HORIZONTAL,
            duration=tokens.SNACK_DURATION_MS,
            open=True,
        )
        page.overlay.append(snack)
        page.update()

        async def _remove() -> None:
            await asyncio.sleep(max(1.0, tokens.SNACK_DURATION_MS / 1000 + 0.5))
            try:
                if snack in page.overlay:
                    page.overlay.remove(snack)
                    page.update()
            except Exception:
                pass

        page.run_task(_remove)
    except Exception as ex:
        logger.warning("Failed to show floating snack: %s", ex)

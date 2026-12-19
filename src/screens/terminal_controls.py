"""Shared terminal input, theme, and close-dialog controls."""

from __future__ import annotations

import flet as ft

from core import theme, tokens
from services.session_manager import SessionEntry

_THEME_PRESETS = ("JetBrains Dark", "Dracula", "Matrix Green", "Colab Light")


def _theme_name() -> str:
    """Return the terminal theme name for the current app light/dark mode."""
    return "Colab Light" if theme.is_light_theme() else "Dracula"


def _write(entry: SessionEntry, payload: bytes) -> None:
    if entry.session is not None:
        entry.session.write(payload)


def _input(entry: SessionEntry, payload: bytes) -> None:
    """Write terminal input bytes directly to the PTY.

    The PTY line discipline delivers control bytes to the foreground process group;
    intercepting them here does not reach guests reliably under proot on Android.
    """
    _write(entry, payload)


def _confirm_close(page: ft.Page, methods, session_key: str, title: str = "") -> None:
    def _yes(_e) -> None:
        page.pop_dialog()
        page.run_task(methods.close_session, session_key)

    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text(
                f"Close {title or session_key}?",
                size=tokens.FONT_LG,
                weight=ft.FontWeight.BOLD,
            ),
            content=ft.Text(
                "The shell is terminated; unsaved work inside it is lost.",
                size=tokens.FONT_SM,
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: page.pop_dialog()),
                ft.FilledButton(
                    "Close",
                    on_click=_yes,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=tokens.RADIUS_PILL),
                        bgcolor=theme.warn(),
                    ),
                ),
            ],
        )
    )

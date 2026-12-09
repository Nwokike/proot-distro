"""Settings — Display defaults, rendered INLINE on the Settings screen.

Termux:X11's real options live here as rows/pills/switches, the way the old
display defaults did; there is no separate settings dialog. The app-side audio
and guest-notification defaults stay beside them.
"""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from core import theme, tokens
from screens.display_settings import build_display_options_panel
from screens.display_sheets.advanced import _advanced_display_controls


def build_display_defaults(
    page: ft.Page,
    methods,
    on_change=None,
    on_apply: Callable[[], None] | None = None,
) -> ft.Control:
    """The display-default surface, inline: every native option + audio."""

    def _audio_changed() -> None:
        if on_change is not None:
            on_change()
        if on_apply is not None:
            on_apply()

    return ft.Column(
        controls=[
            ft.Text("Screen", size=tokens.FONT_XS, color=theme.text_dim()),
            build_display_options_panel(page, methods, on_apply=on_apply),
            _advanced_display_controls(_audio_changed),
        ],
        spacing=tokens.SPACE_XS,
        tight=True,
    )

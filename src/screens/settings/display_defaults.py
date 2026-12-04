"""Settings — Display defaults, rendered INLINE on the Settings screen.

The owner's ruling (2026-11-15): the display defaults belong on the page next
to the terminal defaults, not behind their own subscreen. The native X11 window
owns rendering/input preferences, so this surface keeps only the app-side audio,
microphone and guest-notification defaults (the same controls as the display
sheet's Audio tile).
"""

from __future__ import annotations

import flet as ft

from core import theme, tokens
from screens.display_sheets.advanced import _advanced_display_controls


def build_display_defaults(on_change=None) -> ft.Control:
    """The display-default surface, inline: audio + guest notifications."""
    return ft.Column(
        controls=[
            ft.Text(
                "Rendering, touch mode, extra keys, clipboard and PiP are set in "
                "the native window's X11 settings, not here.",
                size=tokens.FONT_XS,
                color=theme.text_dim(),
            ),
            _advanced_display_controls(),
        ],
        spacing=tokens.SPACE_XS,
        tight=True,
    )

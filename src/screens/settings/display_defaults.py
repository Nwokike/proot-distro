"""Settings — Display defaults, rendered INLINE on the Settings screen.

The app-side audio, microphone and guest-notification defaults stay next to the
terminal defaults. Rendering/input options are Termux:X11's own; the button
opens the complete table instead of sending the user hunting through the native
activity.
"""

from __future__ import annotations

import flet as ft

from core import theme, tokens
from screens.display_sheets.advanced import _advanced_display_controls


def build_display_defaults(on_change=None, on_open=None) -> ft.Control:
    """The display-default surface, inline: all options + audio."""
    return ft.Column(
        controls=[
            ft.Text(
                "Every Termux:X11 option is available here. Rendering, orientation, "
                "input, keyboard and extra keys are the native window's own settings.",
                size=tokens.FONT_XS,
                color=theme.text_dim(),
            ),
            ft.OutlinedButton(
                "All display options",
                icon=ft.Icons.SETTINGS_ROUNDED,
                on_click=on_open,
            ),
            _advanced_display_controls(),
        ],
        spacing=tokens.SPACE_XS,
        tight=True,
    )

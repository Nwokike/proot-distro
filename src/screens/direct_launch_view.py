"""Blank underlay for direct shortcut launches (KTV-style)."""

from __future__ import annotations

import flet as ft

from core import theme, tokens
from core.constants import APP_NAME
from core.state import state
from state.controller_ctx import ControllerMethodsCtx


@ft.component
def DirectLaunchView() -> ft.Control:
    """The app stays as a blank underlay while the native display is in front.

    A pinned app shortcut starts this view before the first Home render, so the
    user lands in the display instead of the full app. Closing the display
    returns here; Open app reveals the normal shell."""
    st, _ = ft.use_state(state)
    methods = ft.use_context(ControllerMethodsCtx)
    page = ft.context.page
    status = st.display_error or st.display_status_text or "Starting the display…"

    def _open_app(_e=None) -> None:
        state.direct_launch = False

    def _stop(_e=None) -> None:
        key = state.active_display
        if key:
            page.run_task(methods.stop_display, key)
        state.direct_launch = False

    controls: list[ft.Control] = [
        ft.Icon(ft.Icons.DESKTOP_WINDOWS_ROUNDED, size=tokens.ICON_XXXL, color=theme.primary()),
        ft.Text(APP_NAME, size=tokens.FONT_LG, weight=ft.FontWeight.BOLD, color=theme.text()),
        ft.Text(
            status,
            size=tokens.FONT_XS,
            color=theme.text_dim(),
            text_align=ft.TextAlign.CENTER,
        ),
        ft.Row(
            controls=[
                ft.FilledButton("Open app", on_click=_open_app),
                ft.TextButton(
                    "Stop display",
                    on_click=_stop,
                    visible=bool(state.active_display),
                ),
            ],
            spacing=tokens.SPACE_SM,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
    ]
    return ft.Container(
        content=ft.Column(
            controls=controls,
            spacing=tokens.SPACE_MD,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        alignment=ft.Alignment.CENTER,
        expand=True,
        bgcolor=theme.surface(),
    )

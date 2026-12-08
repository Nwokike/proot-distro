"""Desktop chooser and install entry point for one container."""

from __future__ import annotations

import flet as ft

from components.ui import pill_dropdown
from core import theme, tokens
from services.desk_service import provision

_NAMES = {"xfce": "XFCE", "lxqt": "LXQt", "mate": "MATE", "kde": "KDE Plasma"}


def show_desktop_install_sheet(page: ft.Page, methods, container: str, caps: dict) -> None:
    supported = provision.supported_desktops(caps)
    reason = provision.unsupported_reason(caps)
    selected = {"value": supported[0] if supported else ""}

    def _select(value: str) -> None:
        selected["value"] = value

    body: list[ft.Control] = [
        ft.Text(
            "Only the desktop session and its required icon, font, mime and dbus "
            "packages are installed. The X server and audio already live in the app. "
            "XFCE is the recommended bare-minimum; KDE is the heaviest and needs "
            "about 4 GB RAM.",
            size=tokens.FONT_XXS,
            color=theme.text_dim(),
        )
    ]
    if supported:
        body.append(
            pill_dropdown(
                "Desktop",
                ft.Icons.DESKTOP_WINDOWS,
                list(supported),
                selected["value"],
                _select,
                tooltip="Desktop environment",
                labels={key: _NAMES.get(key, key) for key in supported},
            )
        )
    else:
        body.append(
            ft.Text(
                reason or "No supported desktop packages for this container.",
                size=tokens.FONT_XS,
                color=theme.warn(),
            )
        )

    def _install(_e) -> None:
        if not selected["value"]:
            return
        page.pop_dialog()

        async def _run() -> None:
            await methods.install_desktop(container, selected["value"])

        page.run_task(_run)

    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text(
                f"Install desktop: {container}", size=tokens.FONT_LG, weight=ft.FontWeight.BOLD
            ),
            content=ft.Column(
                controls=body,
                spacing=tokens.SPACE_SM,
                tight=True,
                width=min(tokens.DIALOG_WIDTH, 420),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: page.pop_dialog()),
                ft.FilledButton(
                    "Install",
                    on_click=_install,
                    disabled=not bool(supported),
                ),
            ],
        )
    )

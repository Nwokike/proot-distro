"""Installed-container card: app-first Open, optional desktop, terminal."""

from __future__ import annotations

import flet as ft

from components import card
from core import theme, tokens
from core.state import state
from screens.container_actions import container_menu_items
from screens.formatting import format_size


def build_container_card(row: dict, page: ft.Page, methods, is_narrow: bool) -> ft.Control:
    cname = row.get("name", "?")
    caps = (state.display_support or {}).get(cname) or {}
    if not caps:
        page.run_task(methods.probe_display, cname)
    has_desktop = bool(caps.get("has_desktop"))
    desktop_label = str(caps.get("desktop") or "desktop")
    probe_error = str(caps.get("error") or "")

    details_col = ft.Column(
        controls=[
            ft.Text(
                cname,
                size=tokens.FONT_MD,
                weight=ft.FontWeight.BOLD,
                color=theme.text(),
            ),
            ft.Text(
                f"{row.get('image', '')} · {format_size(row.get('size_bytes', 0))} · {row.get('arch', '')}",
                size=tokens.FONT_XS,
                color=theme.text_dim(),
            ),
            ft.Text(
                "Could not inspect this container"
                if probe_error
                else (
                    f"Desktop installed: {desktop_label}" if has_desktop else "No desktop installed"
                ),
                size=tokens.FONT_XXS,
                color=theme.warn()
                if probe_error
                else (theme.ok() if has_desktop else theme.text_dim()),
                max_lines=tokens.MAX_LINES_ONE,
                overflow=ft.TextOverflow.ELLIPSIS,
            ),
        ],
        spacing=tokens.SPACE_XXS,
        expand=not is_narrow,
    )

    def _open(_e) -> None:
        if has_desktop:
            page.run_task(methods.open_desktop, cname)
        else:
            page.run_task(methods.open_display, cname)

    btn_open = ft.FilledButton(
        "Open" if has_desktop else "Individual display",
        icon=ft.Icons.PLAY_ARROW_ROUNDED if has_desktop else ft.Icons.WINDOW_ROUNDED,
        tooltip="Open the desktop" if has_desktop else "Run one app or command",
        on_click=_open,
        height=tokens.CONTROL_SM,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=tokens.RADIUS_PILL)),
    )
    btn_terminal = ft.IconButton(
        icon=ft.Icons.TERMINAL_ROUNDED,
        icon_size=tokens.ICON_MD,
        tooltip="Terminal",
        on_click=lambda _e: page.run_task(methods.open_session, cname),
    )
    btn_individual = ft.FilledTonalButton(
        "Individual display",
        icon=ft.Icons.WINDOW_ROUNDED,
        tooltip="Run one app or command on its own display",
        on_click=lambda _e: page.run_task(methods.open_display, cname),
        height=tokens.CONTROL_SM,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=tokens.RADIUS_PILL)),
    )
    # With no desktop the primary button already is the app/command path, so
    # a second identical button would just be noise.
    actions = [btn_open, *([btn_individual] if has_desktop else []), btn_terminal]
    menu_items: list[ft.PopupMenuItem] = []
    if probe_error:
        menu_items.append(
            ft.PopupMenuItem(
                icon=ft.Icons.REFRESH_ROUNDED,
                content=ft.Text("Retry container check", size=tokens.FONT_SM),
                on_click=lambda _e: page.run_task(methods.probe_display, cname),
            )
        )
        menu_items.append(ft.PopupMenuItem(content=ft.Divider(height=1)))
    elif not has_desktop:
        menu_items.append(
            ft.PopupMenuItem(
                icon=ft.Icons.DESKTOP_WINDOWS,
                content=ft.Text("Install desktop…", size=tokens.FONT_SM),
                on_click=lambda _e: page.run_task(methods.open_desktop_install, cname),
            )
        )
        menu_items.append(ft.PopupMenuItem(content=ft.Divider(height=1)))
    menu_items.extend(container_menu_items(page, methods, cname))
    menu_btn = ft.PopupMenuButton(
        icon=ft.Icons.MORE_VERT,
        icon_size=tokens.ICON_MD,
        tooltip="More actions",
        items=menu_items,
    )

    if is_narrow:
        card_content = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Icon(ft.Icons.APPS_ROUNDED, size=tokens.ICON_MD, color=theme.primary()),
                        details_col,
                        menu_btn,
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=tokens.SPACE_SM,
                ),
                ft.Row(
                    controls=actions,
                    spacing=tokens.SPACE_SM,
                    wrap=True,
                ),
            ],
            spacing=tokens.SPACE_SM,
        )
    else:
        card_content = ft.Row(
            controls=[
                ft.Icon(ft.Icons.APPS_ROUNDED, size=tokens.ICON_MD, color=theme.primary()),
                details_col,
                *actions,
                menu_btn,
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=tokens.SPACE_SM,
        )

    return card(card_content, padding=tokens.SPACE_SM)

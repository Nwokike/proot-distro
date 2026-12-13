"""Installed-container card: desktop first, app window and terminal beside it."""

from __future__ import annotations

import flet as ft

from components import card
from components.ui import pill_dropdown
from core import theme, tokens
from core.state import state
from screens.container_actions import container_menu_items
from screens.formatting import format_size
from services import desktop_catalog, proot_service, user_service


def build_container_card(row: dict, page: ft.Page, methods, is_narrow: bool) -> ft.Control:
    cname = row.get("name", "?")
    caps = (state.display_support or {}).get(cname) or {}
    if not caps:
        page.run_task(methods.probe_display, cname)
    has_desktop = bool(caps.get("has_desktop"))
    desktop_label = str(caps.get("desktop") or "desktop")
    probe_error = str(caps.get("error") or "")

    if probe_error:
        status_text, status_color = "Could not inspect this container", theme.warn()
    elif has_desktop:
        status_text, status_color = f"Desktop installed: {desktop_label}", theme.ok()
    else:
        status_text, status_color = "No desktop installed", theme.text_dim()

    people = proot_service.container_users(cname)
    all_names = [str(person.get("name") or "") for person in people if person.get("name")]
    human_names: list[str] = []
    for person in people:
        name = str(person.get("name") or "")
        if not name or name == "root":
            continue
        try:
            uid = int(str(person.get("uid") or ""))
        except ValueError:
            continue
        if 1000 <= uid < 60000:
            human_names.append(name)
    user_names = ["root", *human_names]
    configured = str((state.container_users or {}).get(cname) or state.default_username or "")
    default_name = user_service.default_username()
    current_user = configured if configured in user_names else "root"
    missing_names: list[str] = []
    for candidate in (configured, default_name):
        if (
            candidate
            and candidate != "root"
            and candidate not in all_names
            and candidate not in missing_names
        ):
            missing_names.append(candidate)
    user_options = [
        *user_names,
        *(f"Create {name}" for name in missing_names),
        "New Linux user…",
    ]

    def _pick_user(value: str) -> None:
        if value == "New Linux user…":
            from screens.container_dialogs.linux_user import ask_new_linux_user

            ask_new_linux_user(page, methods, cname)
        elif value.startswith("Create "):
            page.run_task(methods.create_linux_user, cname, value[len("Create ") :])
        else:
            page.run_task(methods.set_container_user, cname, value)

    user_pill = pill_dropdown(
        "User",
        ft.Icons.PERSON_ROUNDED,
        user_options,
        current_user,
        _pick_user,
        tooltip="Default user for this container's terminal, desktop and apps",
    )

    details_col = ft.Column(
        controls=[
            ft.Row(
                controls=[
                    ft.Text(
                        cname,
                        size=tokens.FONT_MD,
                        weight=ft.FontWeight.BOLD,
                        color=theme.text(),
                    ),
                    user_pill,
                ],
                spacing=tokens.SPACE_SM,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                tight=True,
            ),
            ft.Text(
                f"{row.get('image', '')} · {format_size(row.get('size_bytes', 0))} · {row.get('arch', '')}",
                size=tokens.FONT_XS,
                color=theme.text_dim(),
            ),
            ft.Text(
                status_text,
                size=tokens.FONT_XXS,
                color=status_color,
                max_lines=tokens.MAX_LINES_ONE,
                overflow=ft.TextOverflow.ELLIPSIS,
            ),
        ],
        spacing=tokens.SPACE_XXS,
        expand=True,
    )

    def _primary(_e=None) -> None:
        if probe_error:
            page.run_task(methods.open_display, cname)
        elif has_desktop:
            page.run_task(methods.open_desktop, cname)
        else:
            page.run_task(methods.open_desktop_install, cname)

    def _app_window(_e=None) -> None:
        page.run_task(methods.open_display, cname)

    primary_label = (
        "Manual display" if probe_error else ("Open desktop" if has_desktop else "Install desktop")
    )
    primary_icon = ft.Icons.WINDOW_ROUNDED if probe_error else ft.Icons.DESKTOP_WINDOWS_ROUNDED
    btn_primary = ft.FilledButton(
        primary_label,
        icon=primary_icon,
        tooltip="Open this container's desktop"
        if has_desktop
        else "Install a desktop in this container",
        on_click=_primary,
        height=tokens.CONTROL_SM,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=tokens.RADIUS_PILL)),
    )
    btn_terminal = ft.IconButton(
        icon=ft.Icons.TERMINAL_ROUNDED,
        icon_size=tokens.ICON_MD,
        tooltip="Terminal",
        on_click=lambda _e: page.run_task(methods.open_session, cname),
    )
    btn_app = ft.FilledTonalButton(
        "Manual display",
        icon=ft.Icons.WINDOW_ROUNDED,
        tooltip="Run one app or command on its own display",
        on_click=_app_window,
        height=tokens.CONTROL_SM,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=tokens.RADIUS_PILL)),
    )
    actions = [btn_primary, *([] if probe_error else [btn_app]), btn_terminal]

    def _desktop_choices():
        choices = []
        for recipe_id, present in (caps.get("desktops") or {}).items():
            recipe = desktop_catalog.BY_ID.get(recipe_id)
            if present and recipe is not None:
                choices.append(recipe)
        selected = str((state.desktop_selection or {}).get(cname) or "")
        for item in state.desktop_recipes or []:
            if str(item.get("id") or "") != selected:
                continue
            try:
                choices.append(desktop_catalog.from_user(item))
            except (TypeError, ValueError):
                pass
        return choices

    def _choose_desktop(_e=None) -> None:
        choices = _desktop_choices()
        if not choices:
            return

        def _open(recipe) -> None:
            page.pop_dialog()
            page.run_task(methods.open_desktop, cname, recipe.id)

        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("Open which desktop?", size=tokens.FONT_LG),
                content=ft.Column(
                    [
                        ft.ListTile(
                            leading=ft.Icon(ft.Icons.DESKTOP_WINDOWS, color=theme.primary()),
                            title=ft.Text(recipe.label, size=tokens.FONT_SM),
                            subtitle=ft.Text(
                                recipe.start_command,
                                size=tokens.FONT_XS,
                                color=theme.text_dim(),
                            ),
                            on_click=lambda _e, item=recipe: _open(item),
                        )
                        for recipe in choices
                    ],
                    spacing=tokens.SPACE_XXS,
                    tight=True,
                ),
                actions=[ft.TextButton("Cancel", on_click=lambda _e: page.pop_dialog())],
            )
        )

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
    else:
        if len(_desktop_choices()) > 1:
            menu_items.append(
                ft.PopupMenuItem(
                    icon=ft.Icons.LIST_ROUNDED,
                    content=ft.Text("Choose desktop…", size=tokens.FONT_SM),
                    on_click=_choose_desktop,
                )
            )
        menu_items.append(
            ft.PopupMenuItem(
                icon=ft.Icons.DESKTOP_WINDOWS,
                content=ft.Text(
                    "Install another desktop…" if has_desktop else "Install desktop…",
                    size=tokens.FONT_SM,
                ),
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

    tap_target = ft.Container(
        content=ft.Row(
            controls=[
                ft.Icon(ft.Icons.APPS_ROUNDED, size=tokens.ICON_MD, color=theme.primary()),
                details_col,
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=tokens.SPACE_SM,
        ),
        on_click=_primary,
        ink=True,
        expand=True,
        border_radius=tokens.RADIUS_MD,
    )

    if is_narrow:
        card_content = ft.Column(
            controls=[
                ft.Row(
                    controls=[tap_target, menu_btn],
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
            controls=[tap_target, *actions, menu_btn],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=tokens.SPACE_SM,
        )

    return card(card_content, padding=tokens.SPACE_SM)

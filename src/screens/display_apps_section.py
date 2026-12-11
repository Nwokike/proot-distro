"""The Display tab's Apps section: search, filters and chunked rows."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from components import card
from components.app_icon import app_icon
from components.banner_ad import insert_periodic
from components.ui import search_field
from core import theme, tokens
from core.state import state
from screens.display_sheets.sheet_parts import with_sandbox


def build_apps_section(
    *,
    page: ft.Page,
    methods,
    st,
    query: str,
    set_query,
    kind: str,
    set_kind,
    visible_count: int,
    set_visible_count,
) -> tuple[ft.Control, Callable]:
    checks = getattr(page, "_sandbox_checks", None)
    if checks is None:
        checks = {}
        page._sandbox_checks = checks

    def _sandbox_key(container_name: str, cmd: str) -> tuple[str, str]:
        return (container_name, cmd)

    def _sandbox(container_name: str, cmd: str, default: bool) -> bool:
        return bool(checks.setdefault(_sandbox_key(container_name, cmd), default))

    def _sandbox_control(container_name: str, cmd: str, default: bool) -> ft.Control:
        key = _sandbox_key(container_name, cmd)
        checks.setdefault(key, default)

        def _changed(e) -> None:
            checks[key] = bool(e.control.value)
            # Reactive: rebuild the row so the visible command includes the flag.
            state.sandbox_revision += 1

        return ft.Checkbox(
            label="no sandbox",
            value=bool(checks[key]),
            label_style=ft.TextStyle(size=tokens.FONT_XXS, color=theme.text_dim()),
            on_change=_changed,
        )

    def _launch_cmd(container_name: str, cmd: str) -> str:
        return with_sandbox(cmd, bool(checks.get(_sandbox_key(container_name, cmd), False)))

    def _command_line(container_name: str, cmd: str) -> str:
        return " · ".join(
            part for part in (_launch_cmd(container_name, cmd), container_name) if part
        )

    def _preset_options(preset: dict) -> dict | None:
        if not (preset.get("work_dir") or preset.get("env")):
            return None
        opts = {}
        if preset.get("work_dir"):
            opts["work_dir"] = preset["work_dir"]
        if preset.get("env"):
            opts["env"] = list(preset["env"])
        return opts

    def _delete_preset(name: str):
        def _handler(_e) -> None:
            page.run_task(methods.delete_app_preset, name)

        return _handler

    def _detected_item(container_name: str, app: dict) -> dict:
        return {
            "kind": "detected",
            "label": str(app.get("label", "")),
            "cmd": str(app.get("cmd", "")),
            "container": container_name,
            "icon": app.get("icon"),
            "icon_raster": app.get("icon_raster"),
            "data": app,
        }

    def _preset_item(preset: dict) -> dict:
        cmd = str(preset.get("cmd", ""))
        container_name = str(preset.get("container", ""))
        app = next(
            (
                item
                for item in (st.detected_apps or {}).get(container_name, [])
                if item.get("cmd") == cmd
            ),
            None,
        )
        return {
            "kind": "saved",
            "label": str(preset.get("name", "")),
            "cmd": cmd,
            "container": container_name,
            "icon": app.get("icon") if app else None,
            "icon_raster": app.get("icon_raster") if app else None,
            "data": preset,
        }

    def _detected_row(item: dict) -> ft.Control:
        container_name = item["container"]
        cmd = item["cmd"]
        checks.setdefault(_sandbox_key(container_name, cmd), False)
        command_text = ft.Text(
            _command_line(container_name, cmd),
            size=tokens.FONT_XS,
            color=theme.text_dim(),
        )

        def _run(_e) -> None:
            page.run_task(
                methods.start_display,
                container_name,
                _launch_cmd(container_name, cmd),
                None,
                None,
            )

        def _pin(_e) -> None:
            page.run_task(
                methods.pin_shortcut,
                container_name,
                item["label"],
                _launch_cmd(container_name, cmd),
                None,
                item.get("icon_raster") or item["icon"],
            )

        return ft.ListTile(
            leading=app_icon(item["icon"], color=theme.primary()),
            title=ft.Text(
                item["label"],
                size=tokens.FONT_SM,
                weight=ft.FontWeight.W_600,
                color=theme.text(),
            ),
            subtitle=ft.Column(
                controls=[
                    command_text,
                    _sandbox_control(container_name, cmd, False),
                ],
                spacing=0,
                tight=True,
            ),
            trailing=ft.IconButton(
                icon=ft.Icons.ADD_TO_HOME_SCREEN,
                icon_size=tokens.ICON_SM,
                tooltip="Add to home screen",
                on_click=_pin,
            ),
            on_click=_run,
        )

    def _saved_row(item: dict) -> ft.Control:
        preset = item["data"]
        container_name = item["container"]
        cmd = item["cmd"]
        checks.setdefault(_sandbox_key(container_name, cmd), False)
        command_text = ft.Text(
            _command_line(container_name, cmd),
            size=tokens.FONT_XS,
            color=theme.text_dim(),
        )

        def _pin(_e) -> None:
            page.run_task(
                methods.pin_shortcut,
                container_name,
                item["label"],
                _launch_cmd(container_name, cmd),
                _preset_options(preset),
                item.get("icon_raster") or item["icon"],
            )

        def _run(_e) -> None:
            if not container_name:
                return
            page.run_task(
                methods.start_display,
                container_name,
                _launch_cmd(container_name, cmd),
                None,
                _preset_options(preset),
            )

        return ft.ListTile(
            leading=app_icon(
                item["icon"],
                fallback=ft.Icons.BOOKMARK_ROUNDED,
                color=theme.primary(),
            ),
            title=ft.Text(
                item["label"],
                size=tokens.FONT_SM,
                weight=ft.FontWeight.W_600,
                color=theme.text(),
            ),
            subtitle=ft.Column(
                controls=[
                    command_text,
                    _sandbox_control(container_name, cmd, False),
                ],
                spacing=0,
                tight=True,
            ),
            trailing=ft.Row(
                controls=[
                    ft.IconButton(
                        icon=ft.Icons.ADD_TO_HOME_SCREEN,
                        icon_size=tokens.ICON_SM,
                        tooltip="Add to home screen",
                        on_click=_pin,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                        icon_size=tokens.ICON_SM,
                        tooltip="Delete preset",
                        on_click=_delete_preset(str(preset.get("name", ""))),
                    ),
                ],
                spacing=tokens.SPACE_XXS,
                tight=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            on_click=_run,
        )

    def _app_row(item: dict) -> ft.Control:
        return _saved_row(item) if item["kind"] == "saved" else _detected_row(item)

    app_items = [
        _detected_item(container_name, app)
        for container_name, apps in sorted((st.detected_apps or {}).items())
        for app in apps
    ]
    app_items.extend(
        _preset_item(preset) for preset in st.app_presets or [] if preset.get("container")
    )

    q = query.strip().lower()
    filtered = [
        item
        for item in app_items
        if (kind == "all" or item["kind"] == kind)
        and (not q or q in f"{item['label']} {item['cmd']} {item['container']}".lower())
    ]
    filtered.sort(
        key=lambda item: (
            item["kind"] != "detected",
            item["container"].lower(),
            item["label"].lower(),
        )
    )
    total = len(filtered)
    visible = filtered[:visible_count]
    rows = insert_periodic(
        [_app_row(item) for item in visible], "display-presets", every=10, page=page
    )

    def _kind_pill(value: str, label: str) -> ft.Control:
        active = kind == value
        return ft.Container(
            content=ft.Text(
                label,
                size=tokens.FONT_XS,
                weight=ft.FontWeight.W_600,
                color=theme.WHITE if active else theme.text_dim(),
            ),
            bgcolor=theme.primary() if active else theme.TRANSPARENT,
            border_radius=tokens.RADIUS_PILL,
            padding=ft.Padding(
                tokens.SPACE_MD, tokens.SPACE_XXS, tokens.SPACE_MD, tokens.SPACE_XXS
            ),
            ink=True,
            on_click=lambda _e: set_kind(value),
        )

    filter_row = ft.Container(
        content=ft.Row(
            controls=[
                _kind_pill("all", "All"),
                _kind_pill("detected", "Detected"),
                _kind_pill("saved", "Saved"),
            ],
            spacing=tokens.SPACE_XXS,
        ),
        border=ft.Border.all(tokens.HAIRLINE, theme.glass_border()),
        border_radius=tokens.RADIUS_PILL,
        padding=ft.Padding.all(tokens.SPACE_XXS),
        alignment=ft.Alignment.CENTER,
    )
    search = search_field(
        hint="Filter apps by name, command or container",
        value=query,
        on_change=lambda e: set_query(e.control.value or ""),
    )
    count_chip = ft.Container(
        content=ft.Text(
            f"{total}",
            size=tokens.FONT_XS,
            weight=ft.FontWeight.W_600,
            color=theme.primary(),
        ),
        bgcolor=ft.Colors.with_opacity(tokens.OPACITY_TINT, theme.primary()),
        border_radius=tokens.RADIUS_PILL,
        padding=ft.Padding(tokens.SPACE_SM, tokens.SPACE_XXS, tokens.SPACE_SM, tokens.SPACE_XXS),
    )
    header_row = ft.Row(
        [search, count_chip],
        spacing=tokens.SPACE_SM,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    if total:
        footer: list[ft.Control] = [
            ft.Text(
                (
                    f"Showing {len(visible)} of {total} apps"
                    if len(visible) < total
                    else f"{total} app{'s' if total != 1 else ''}"
                ),
                size=tokens.FONT_XXS,
                color=theme.text_dim(),
            )
        ]
        if len(visible) < total:
            footer.append(
                ft.TextButton(
                    "Show more",
                    icon=ft.Icons.EXPAND_MORE_ROUNDED,
                    on_click=lambda _e: set_visible_count(min(total, visible_count + 100)),
                )
            )
        body: list[ft.Control] = [header_row, filter_row, *rows, *footer]
    else:
        message = (
            f"No apps match “{query.strip()}”."
            if q
            else (
                "No saved apps yet. Save a preset from the Manual display sheet."
                if kind == "saved"
                else "No apps yet. Install apps in a container or save a preset."
            )
        )
        body = [
            header_row,
            filter_row,
            ft.Text(message, size=tokens.FONT_XS, color=theme.text_dim()),
        ]

    def _on_scroll(e) -> None:
        if total and len(visible) < total:
            extent = getattr(e, "max_scroll_extent", 0) or 0
            if e.pixels >= max(0.0, extent - 600):
                set_visible_count(min(total, visible_count + 100))

    return card(ft.Column(body, spacing=tokens.SPACE_XXS), padding=tokens.SPACE_SM), _on_scroll

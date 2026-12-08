"""Display tab: running sessions, distro cards, and presets."""

from __future__ import annotations

import asyncio

import flet as ft

from components import card, containers_required_empty_state, section_header
from components.app_icon import app_icon
from components.banner_ad import insert_periodic, pooled_banner_ad
from core import styles, theme, tokens
from core.constants import AD_SLOT_DISPLAY
from core.state import state
from screens.display_rows import failed_rows, session_rows
from screens.display_sheets.sheet_parts import sandbox_default, with_sandbox
from state.controller_ctx import ControllerMethodsCtx

GESTURE_HINT = "The desktop opens in a native X11 window; its own toolbar has keyboard, touch mode and settings."


def _section(title: str, action, rows: list[ft.Control]) -> ft.Control:
    """A display section: title in the header, cards under it."""
    return ft.Column(
        controls=[section_header(title, action=action), *rows],
        spacing=tokens.SPACE_SM,
    )


@ft.component
def DisplayView() -> ft.Control:
    """The Display tab: running sessions on top, then one card per container."""
    st, _ = ft.use_state(state)
    methods = ft.use_context(ControllerMethodsCtx)
    page = ft.context.page
    controller = getattr(page, "_controller", None)
    manager = getattr(controller, "desk_manager", None)
    refreshing, set_refreshing = ft.use_state(False)
    sandbox, set_sandbox = ft.use_state({})

    # Idempotent probes let a stale list refresh without an app restart.
    for row in st.containers or []:
        name = row.get("name", "")
        if not name:
            continue
        if name not in (st.display_support or {}):
            page.run_task(methods.probe_display, name)
        page.run_task(methods.probe_apps, name)

    sections: list[ft.Control] = []
    # Subscribes this view to session transitions.
    _ = st.display_sessions_rev
    running = manager.visible() if manager else []

    if state.display_error:
        sections.append(
            ft.Text(
                state.display_error,
                size=tokens.FONT_XS,
                color=theme.warn(),
                selectable=True,
            )
        )

    if running:
        sections.append(
            _section("Individual displays", None, session_rows(running, page=page, methods=methods))
        )

    failed = manager.failed() if manager else []
    if failed:
        sections.append(
            _section(
                "Failed individual displays", None, failed_rows(failed, page=page, methods=methods)
            )
        )

    # The progress card is driven by state.display_status.
    starting_key = ""
    if st.display_status == "starting":
        starting = manager.starting() if manager else []
        if starting:
            starting_key = starting[0].key
    if starting_key:

        def _cancel(_e) -> None:
            page.run_task(methods.stop_display, starting_key)

        sections.insert(
            0,
            card(
                ft.Row(
                    controls=[
                        ft.ProgressRing(
                            width=tokens.PROGRESS_RING_MD, height=tokens.PROGRESS_RING_MD
                        ),
                        ft.Text(
                            st.display_status_text or f"starting {starting_key}…",
                            size=tokens.FONT_SM,
                            color=theme.text(),
                            expand=True,
                        ),
                        ft.TextButton("Cancel", on_click=_cancel),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=tokens.SPACE_SM,
                ),
                padding=tokens.SPACE_SM,
            ),
        )

    containers = [row.get("name", "?") for row in st.containers]
    if not containers and not running and not starting_key:
        return containers_required_empty_state(page, ad_slot="display-empty")

    # State the native-window gestures up front.
    sections.append(ft.Text(GESTURE_HINT, size=tokens.FONT_XXS, color=theme.text_dim()))

    def _refresh_presets(_e=None) -> None:
        """Force a fresh app scan for every container (CollabShell refresh)."""

        async def _do() -> None:
            set_refreshing(True)
            try:
                await asyncio.gather(
                    *(methods.probe_apps(name, True) for name in containers if name)
                )
            finally:
                set_refreshing(False)

        page.run_task(_do)

    # Distros first; presets last because they grow with installed apps.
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

    def _manual_preset_row(preset: dict) -> ft.Control:
        """A saved preset row."""
        cmd = str(preset.get("cmd", ""))
        container_name = str(preset.get("container", ""))
        checked = bool(sandbox.get(cmd, False))
        preset_icon = next(
            (
                app.get("icon")
                for app in (st.detected_apps or {}).get(container_name, [])
                if app.get("cmd") == cmd
            ),
            None,
        )

        def _pin(_e) -> None:
            page.run_task(
                methods.pin_shortcut,
                container_name,
                str(preset.get("name", cmd)),
                with_sandbox(cmd, checked),
                _preset_options(preset),
                preset_icon,
            )

        def _run(_e) -> None:
            if not container_name:
                return
            page.run_task(
                methods.start_display,
                container_name,
                with_sandbox(cmd, bool(sandbox.get(cmd, False))),
                None,
                _preset_options(preset),
            )

        return ft.ListTile(
            is_three_line=True,
            leading=app_icon(
                preset_icon,
                fallback=ft.Icons.BOOKMARK_ROUNDED,
                color=theme.primary(),
            ),
            title=ft.Text(
                str(preset.get("name", "")),
                size=tokens.FONT_SM,
                weight=ft.FontWeight.W_600,
                color=theme.text(),
            ),
            subtitle=ft.Column(
                controls=[
                    ft.Text(
                        " · ".join(
                            part for part in (with_sandbox(cmd, checked), container_name) if part
                        ),
                        size=tokens.FONT_XS,
                        color=theme.text_dim(),
                    ),
                    ft.Row(
                        controls=[
                            ft.Checkbox(
                                label="no sandbox",
                                value=checked,
                                scale=tokens.SWITCH_SCALE,
                                tooltip="Add --no-sandbox for this app "
                                "(Chromium and Electron need it)",
                                on_change=lambda e, c=cmd: set_sandbox(
                                    {**sandbox, c: bool(e.control.value)}
                                ),
                            ),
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
                ],
                spacing=tokens.SPACE_XXS,
                tight=True,
            ),
            on_click=_run,
        )

    def _display_card(name: str) -> ft.Control:
        caps = (st.display_support or {}).get(name) or {}

        def _open(_e) -> None:
            page.run_task(methods.open_display, name)

        return card(
            ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Icon(
                            ft.Icons.DESKTOP_WINDOWS,
                            size=tokens.ICON_MD,
                            color=theme.primary(),
                        ),
                        ft.Column(
                            controls=[
                                ft.Text(
                                    name,
                                    size=tokens.FONT_LG,
                                    weight=ft.FontWeight.W_600,
                                    color=theme.text(),
                                ),
                                ft.Text(
                                    caps.get("os", {}).get("pretty_name", ""),
                                    size=tokens.FONT_XS,
                                    color=theme.text_dim(),
                                ),
                            ],
                            spacing=tokens.SPACE_XXS,
                            expand=True,
                        ),
                        ft.FilledButton(
                            "Individual display",
                            icon=ft.Icons.WINDOW_ROUNDED,
                            on_click=_open,
                            height=tokens.CONTROL_SM,
                            style=styles.pill_button_style(),
                        ),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=tokens.SPACE_SM,
                ),
                on_click=_open,
                ink=True,
            ),
            padding=tokens.SPACE_SM,
        )

    if containers:
        sections.append(_section("Distros", None, [_display_card(n) for n in containers]))
        sections.append(pooled_banner_ad(AD_SLOT_DISPLAY, page))

    detected_rows: list[ft.Control] = []
    for container_name, apps in sorted((st.detected_apps or {}).items()):
        for app in apps:
            cmd = str(app.get("cmd", ""))
            # Only Chromium/Electron families default to --no-sandbox.
            checked = bool(sandbox.get(cmd, sandbox_default(cmd)))

            def _run_detected(_e, c=container_name, command=cmd) -> None:
                page.run_task(
                    methods.start_display,
                    c,
                    with_sandbox(command, bool(sandbox.get(command, sandbox_default(command)))),
                    None,
                    None,
                )

            def _pin_detected(_e, c=container_name, app=app, checked=checked) -> None:
                page.run_task(
                    methods.pin_shortcut,
                    c,
                    str(app.get("label", "")),
                    with_sandbox(str(app.get("cmd", "")), checked),
                    None,
                    app.get("icon"),
                )

            detected_rows.append(
                ft.ListTile(
                    is_three_line=True,
                    leading=app_icon(
                        app.get("icon"),
                        color=theme.primary(),
                    ),
                    title=ft.Text(
                        app["label"],
                        size=tokens.FONT_SM,
                        weight=ft.FontWeight.W_600,
                        color=theme.text(),
                    ),
                    subtitle=ft.Column(
                        controls=[
                            ft.Text(
                                " · ".join(
                                    part
                                    for part in (
                                        with_sandbox(cmd, checked),
                                        container_name,
                                    )
                                    if part
                                ),
                                size=tokens.FONT_XS,
                                color=theme.text_dim(),
                            ),
                            ft.Row(
                                controls=[
                                    ft.Checkbox(
                                        label="no sandbox",
                                        value=checked,
                                        scale=tokens.SWITCH_SCALE,
                                        tooltip="Add --no-sandbox for this app "
                                        "(Chromium and Electron need it)",
                                        on_change=lambda e, c=cmd: set_sandbox(
                                            {**sandbox, c: bool(e.control.value)}
                                        ),
                                    )
                                ],
                                spacing=tokens.SPACE_XXS,
                                tight=True,
                            ),
                        ],
                        spacing=tokens.SPACE_XXS,
                        tight=True,
                    ),
                    trailing=ft.IconButton(
                        icon=ft.Icons.ADD_TO_HOME_SCREEN,
                        icon_size=tokens.ICON_SM,
                        tooltip="Add to home screen",
                        on_click=_pin_detected,
                    ),
                    on_click=_run_detected,
                )
            )
    preset_rows: list[ft.Control] = list(detected_rows)
    preset_rows.extend(
        _manual_preset_row(preset) for preset in st.app_presets or [] if preset.get("container")
    )
    # Banner every 5 presets, never after the last.
    preset_rows = insert_periodic(preset_rows, "display-presets", page=page)
    preset_content: ft.Control = (
        ft.Column(controls=preset_rows, spacing=tokens.SPACE_XXS)
        if preset_rows
        else ft.Text(
            "No presets yet. Install apps in a container or save a preset from the display sheet.",
            size=tokens.FONT_XS,
            color=theme.text_dim(),
        )
    )
    refresh_action = ft.Row(
        controls=[
            ft.ProgressRing(
                width=tokens.PROGRESS_RING_SM,
                height=tokens.PROGRESS_RING_SM,
                stroke_width=tokens.PROGRESS_RING_STROKE,
                visible=refreshing,
            ),
            ft.IconButton(
                icon=ft.Icons.REFRESH_ROUNDED,
                icon_size=tokens.ICON_SM,
                tooltip="Scan every container again for installed apps",
                disabled=refreshing,
                on_click=_refresh_presets,
            ),
        ],
        spacing=tokens.SPACE_XS,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        tight=True,
    )
    sections.append(
        _section(
            "Individual app presets",
            refresh_action,
            [card(preset_content, padding=tokens.SPACE_SM)],
        )
    )

    sections.append(ft.Container(height=tokens.NAV_BAR_CLEARANCE))
    return ft.Column(
        controls=sections,
        spacing=tokens.SPACE_SM,
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )

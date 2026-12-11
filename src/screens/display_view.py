"""Display tab: running sessions, distro cards, and apps."""

from __future__ import annotations

import asyncio

import flet as ft

from components import card, containers_required_empty_state, section_header
from components.banner_ad import pooled_banner_ad
from core import styles, theme, tokens
from core.constants import AD_SLOT_DISPLAY
from core.state import state
from screens.display_apps_section import build_apps_section
from screens.display_rows import failed_rows, session_rows
from state.controller_ctx import ControllerMethodsCtx

GESTURE_HINT = (
    "The desktop opens in a native X11 window; its own toolbar has keyboard, "
    "touch mode and settings."
)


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
    query, set_query = ft.use_state("")
    kind, set_kind = ft.use_state("all")
    # Show a useful first page so app counts stay stable between visits;
    # only genuinely long lists paginate.
    visible_count, set_visible_count = ft.use_state(150)
    ft.use_effect(lambda: set_visible_count(150), [query, kind])

    # Probe each container once per page session (the refresh actions force a
    # rescan); scheduling these on every render was task churn.
    probed = getattr(page, "_display_probed", None)
    if probed is None:
        probed = set()
        page._display_probed = probed
    for row in st.containers or []:
        name = row.get("name", "")
        if not name or name in probed:
            continue
        probed.add(name)
        page.run_task(methods.probe_display, name)
        page.run_task(methods.probe_apps, name)

    sections: list[ft.Control] = []
    # Subscribes this view to session transitions.
    _ = st.display_sessions_rev
    # The no-sandbox checkbox rebuilds the rows so the command text shows the
    # flag that will actually run.
    _ = st.sandbox_revision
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
            _section("Displays", None, session_rows(running, page=page, methods=methods))
        )

    failed = manager.failed() if manager else []
    if failed:
        sections.append(
            _section("Failed displays", None, failed_rows(failed, page=page, methods=methods))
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
                            "Manual display",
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

    apps_card, apps_on_scroll = build_apps_section(
        page=page,
        methods=methods,
        st=st,
        query=query,
        set_query=set_query,
        kind=kind,
        set_kind=set_kind,
        visible_count=visible_count,
        set_visible_count=set_visible_count,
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
    sections.append(_section("Apps", refresh_action, [apps_card]))

    sections.append(ft.Container(height=tokens.NAV_BAR_CLEARANCE))

    def _on_scroll(e) -> None:
        apps_on_scroll(e)

    return ft.ListView(
        controls=sections,
        spacing=tokens.SPACE_SM,
        expand=True,
        build_controls_on_demand=True,
        on_scroll=_on_scroll,
        scroll_interval=150,
    )

"""Main shell: fixed header bar, tab body and navigation bar."""

from __future__ import annotations

import flet as ft

from components.app_header import AppHeader
from core import theme, tokens
from core.state import state
from screens import (
    DisplayView,
    DistroView,
    FilesView,
    OnboardingView,
    SessionSelectorView,
    SettingsView,
    TerminalView,
)

TAB_DISTRO = 0
TAB_TERMINAL = 1
TAB_DISPLAY = 2
TAB_FILES = 3

_TABS = (
    ("Home", ft.Icons.APPS),
    ("Terminal", ft.Icons.TERMINAL),
    ("Display", ft.Icons.DESKTOP_WINDOWS),
    ("Files", ft.Icons.FOLDER_OUTLINED),
    ("Settings", ft.Icons.SETTINGS),
)


def _session_entry(controller, active_container: str | None) -> object | None:
    if controller is None or not active_container:
        return None
    manager = getattr(controller, "session_manager", None)
    if manager is None:
        return None
    return manager.entries.get(active_container)


@ft.component
def AppShell() -> ft.Control:
    # use_state subscribes this component to the observable; attribute reads alone do not re-render.
    st, _ = ft.use_state(state)
    page = ft.context.page
    active_tab, set_active_tab = ft.use_state(TAB_DISTRO)
    controller = getattr(page, "_controller", None)

    def _on_change(e):
        set_active_tab(int(e.data))

    if not st.app_ready:
        _ = st.startup_stage
        from components.brand_hero import app_icon_svg

        return ft.Container(
            content=ft.Column(
                [
                    ft.Image(
                        src=app_icon_svg(),
                        width=tokens.HERO_ICON_SIZE,
                        height=tokens.HERO_ICON_SIZE,
                        fit=ft.BoxFit.CONTAIN,
                        color=None if theme.is_light_theme() else theme.WHITE,
                        color_blend_mode=ft.BlendMode.SRC_IN,
                        error_content=ft.Icon(ft.Icons.TERMINAL, size=tokens.ICON_HERO),
                    ),
                    ft.Container(height=tokens.SPACE_XL),
                    ft.ProgressRing(
                        width=tokens.PROGRESS_RING_XL,
                        height=tokens.PROGRESS_RING_XL,
                        stroke_width=tokens.PROGRESS_RING_STROKE_THICK,
                        color=theme.primary(),
                    ),
                    ft.Container(height=tokens.SPACE_MD),
                    ft.Text(
                        st.startup_stage or "Starting…",
                        size=tokens.FONT_XS,
                        color=theme.text_dim(),
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=tokens.SPACE_NONE,
            ),
            expand=True,
            alignment=ft.Alignment.CENTER,
            bgcolor=theme.bg(),
        )

    if not st.onboarding_done:
        return OnboardingView()

    entry = _session_entry(controller, st.active_session)
    fullscreen = st.terminal_fullscreen
    dmanager = getattr(controller, "desk_manager", None)
    background_displays = dmanager.running() if dmanager else []
    if entry is not None:
        # Key by session id or Flet patches the new MobileTerminal onto the old widget's control id.
        body = TerminalView(entry, key=entry.key)
    elif active_tab == TAB_DISTRO:
        body = DistroView()
    elif active_tab == TAB_TERMINAL:
        body = SessionSelectorView()
    elif active_tab == TAB_DISPLAY:
        body = DisplayView()
    elif active_tab == TAB_FILES:
        body = FilesView()
    else:
        body = SettingsView()

    chrome: list[ft.Control] = []
    if entry is None:
        chrome.append(
            AppHeader(
                _TABS[active_tab][0],
                lambda: page.run_task(controller.cycle_theme_mode),
                page=page,
            )
        )
    if background_displays:
        names = ", ".join(s.key for s in background_displays)

        def _show_displays(_e=None) -> None:
            # Detach the shell (do not close it) so the Display tab can show.
            state.active_session = None
            state.terminal_fullscreen = False
            set_active_tab(TAB_DISPLAY)

        chrome.append(
            ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Icon(
                            ft.Icons.DESKTOP_WINDOWS,
                            size=tokens.ICON_SM,
                            color=theme.primary(),
                        ),
                        ft.Text(
                            f"display running: {names}",
                            size=tokens.FONT_SM,
                            color=theme.text(),
                            expand=True,
                            max_lines=tokens.MAX_LINES_ONE,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Icon(ft.Icons.ARROW_FORWARD_ROUNDED, size=tokens.ICON_SM),
                    ],
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=tokens.SPACE_SM,
                ),
                bgcolor=ft.Colors.with_opacity(tokens.OPACITY_LIGHT, theme.primary()),
                padding=ft.Padding(
                    tokens.SPACE_SM, tokens.SPACE_XS, tokens.SPACE_SM, tokens.SPACE_XS
                ),
                border_radius=tokens.RADIUS_MD,
                ink=True,
                on_click=_show_displays,
            )
        )
    chrome.append(ft.Container(content=body, expand=True, bgcolor=theme.bg()))
    if entry is None and not fullscreen:
        chrome.append(
            ft.NavigationBar(
                destinations=[
                    ft.NavigationBarDestination(icon=icon, label=label) for label, icon in _TABS
                ],
                selected_index=active_tab,
                on_change=_on_change,
                bgcolor=theme.surface(),
                indicator_color=ft.Colors.with_opacity(tokens.OPACITY_MEDIUM, theme.primary()),
                label_behavior=ft.NavigationBarLabelBehavior.ALWAYS_SHOW,
            )
        )

    return ft.SafeArea(
        content=ft.Column(controls=chrome, spacing=tokens.SPACE_NONE, expand=True),
        expand=True,
    )

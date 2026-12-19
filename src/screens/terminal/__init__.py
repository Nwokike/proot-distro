"""Terminal screen: header, tabs, MobileTerminal and its FAB actions."""

from __future__ import annotations

import flet as ft

try:
    from flet_terminal import BUILTIN_THEMES, MobileTerminal

    _HAS_TERMINAL = True
except ImportError:
    BUILTIN_THEMES = {}
    MobileTerminal = None
    _HAS_TERMINAL = False

from components.app_header import theme_button
from components.banner_ad import pooled_banner_ad
from core import theme, tokens
from core.constants import AD_SLOT_TERMINAL
from core.state import state
from core.styles import status_dot
from screens.terminal_controls import (
    _confirm_close,
    _theme_name,
)
from services.session_manager import SessionEntry
from state.controller_ctx import ControllerMethodsCtx

from . import menu, wiring


def _show_help(page: ft.Page, methods) -> None:
    from screens.help import show_help_sheet

    show_help_sheet(page, methods)


TERMINAL_SCROLLBACK_LINES = tokens.TERMINAL_SCROLLBACK_LINES


@ft.component
def TerminalView(entry: SessionEntry) -> ft.Control:
    page = ft.context.page
    methods = ft.use_context(ControllerMethodsCtx)
    st, _ = ft.use_state(state)
    fullscreen = st.terminal_fullscreen
    controller = getattr(page, "_controller", None)
    manager = getattr(controller, "session_manager", None)

    # Wakelock keeps screen/CPU awake during active terminal sessions
    def _sync_wakelock():
        wl = getattr(page, "wakelock", None)
        if wl is None:
            return None
        try:
            page.run_task(wl.enable)
        except RuntimeError:
            pass

        def _cleanup():
            # Effect cleanup can run after the page session is destroyed —
            # page.run_task then raises "An attempt to fetch destroyed session".
            try:
                page.run_task(wl.disable)
            except RuntimeError:
                pass

        return _cleanup

    ft.on_mounted(_sync_wakelock)

    if entry.mt is None and _HAS_TERMINAL:
        _term_defaults = getattr(state, "terminal_settings", None) or {}
        entry.mt = MobileTerminal(
            show_extra_keys=True,
            show_search=False,
            show_settings=False,
            # Widget-side LINE cap; the entry bounds its replay buffer by BYTES.
            scrollback=TERMINAL_SCROLLBACK_LINES,
            font_family=tokens.MONO_FONT,
            font_size=float(_term_defaults.get("font_size") or 0) or 11.0,
            cursor_style="block",
            cursor_blink=bool(_term_defaults.get("cursor_blink", True)),
            theme=BUILTIN_THEMES.get(str(_term_defaults.get("theme") or "") or _theme_name()),
            auto_focus=False,
            expand=True,
        )

    mt = entry.mt

    def _open_new_session_sheet() -> None:
        menu.open_new_session_sheet(page, methods, manager)

    if mt is not None and not entry.wired:
        wiring.wire_terminal(entry, mt, page, manager, methods, _open_new_session_sheet)
        # Live output must target this page's event loop.
        entry.loop = getattr(page, "loop", None)

    def _apply_app_theme() -> None:
        """Apply the app theme to shells that do not have an explicit terminal theme."""
        if not manager:
            return
        saved = str((getattr(state, "terminal_settings", None) or {}).get("theme") or "")
        for e in manager.entries.values():
            if e.mt is None:
                continue
            if getattr(e, "terminal_theme", "") or saved:
                continue
            e.mt.set_theme(_theme_name())

    ft.use_effect(_apply_app_theme, [state.theme_revision])

    def _toggle_fullscreen(_e=None) -> None:
        state.terminal_fullscreen = not st.terminal_fullscreen

    def _browse_files() -> None:
        from screens.files.modal import show_manage_files_modal

        show_manage_files_modal(page, entry.container)

    # Keep a page-level FAB owned by this view; update the view so it appears immediately.
    _fab_ref = ft.Ref[ft.FloatingActionButton]()

    def _sync_fab():
        try:
            view = page.views[0]
        except Exception:
            return None
        current = view.floating_action_button
        if current is not None and current is not _fab_ref.current:
            return None
        fab = menu.build_terminal_fab(
            page,
            methods,
            entry,
            manager,
            fullscreen,
            _toggle_fullscreen,
            _browse_files,
            _open_new_session_sheet,
        )
        _fab_ref.current = fab
        view.floating_action_button = fab
        try:
            view.update()
        except Exception:
            pass

        def _cleanup():
            try:
                if view.floating_action_button is _fab_ref.current:
                    view.floating_action_button = None
                    _fab_ref.current = None
                    view.update()
            except Exception:
                pass

        return _cleanup

    ft.use_effect(_sync_fab, [fullscreen, entry.key, state.terminal_theme_rev])

    status_indicators: list[ft.Control] = [status_dot(entry.ready)]
    if not entry.ready:
        status_indicators.append(
            ft.ProgressRing(
                width=tokens.PROGRESS_RING_XS,
                height=tokens.PROGRESS_RING_XS,
                stroke_width=tokens.PROGRESS_RING_STROKE,
            )
        )

    tab_chips: list[ft.Control] = []
    if manager:
        for key, e in manager.entries.items():
            is_active = key == st.active_session
            tab_chips.append(
                ft.Container(
                    content=ft.Row(
                        controls=[
                            ft.Icon(
                                ft.Icons.TERMINAL_ROUNDED,
                                size=tokens.ICON_XS,
                                color=theme.primary() if is_active else theme.text_dim(),
                            ),
                            ft.Text(
                                e.title or key,
                                size=tokens.FONT_XS,
                                color=theme.primary() if is_active else theme.text(),
                                weight=ft.FontWeight.W_600 if is_active else ft.FontWeight.W_400,
                            ),
                            ft.GestureDetector(
                                content=ft.Icon(
                                    ft.Icons.CLOSE_ROUNDED,
                                    size=tokens.ICON_XS,
                                    color=theme.text_dim(),
                                ),
                                on_tap=lambda _evt, k=key, t=e.title: _confirm_close(
                                    page, methods, k, t or k
                                ),
                            ),
                        ],
                        spacing=tokens.SPACE_XXS,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=ft.Padding(
                        tokens.SPACE_SM, tokens.SPACE_XXS, tokens.SPACE_XS, tokens.SPACE_XXS
                    ),
                    border_radius=tokens.RADIUS_SM,
                    bgcolor=ft.Colors.with_opacity(tokens.OPACITY_MEDIUM, theme.primary())
                    if is_active
                    else theme.TRANSPARENT,
                    border=ft.Border.all(
                        1,
                        ft.Colors.with_opacity(tokens.OPACITY_SELECTED, theme.primary())
                        if is_active
                        else ft.Colors.with_opacity(tokens.OPACITY_LIGHT, theme.text_dim()),
                    ),
                    on_click=lambda _evt, k=key: setattr(state, "active_session", k),
                    ink=True,
                )
            )

    tab_chips.append(
        ft.IconButton(
            icon=ft.Icons.ADD_ROUNDED,
            icon_size=tokens.ICON_SM,
            tooltip="New Terminal (same container gets a second shell)",
            on_click=lambda _e: _open_new_session_sheet(),
        )
    )

    def _refresh_terminal(_e=None) -> None:
        if mt is not None:
            mt.clear_pending()
            entry.replay(mt.send_bytes)

    # Do not mutate mounted controls during render; set visibility on fresh wrappers.
    header_chrome = ft.Row(
        controls=[
            ft.IconButton(
                icon=ft.Icons.ARROW_BACK_ROUNDED,
                icon_size=tokens.ICON_MD,
                tooltip="Back to the session list (the shell stays alive)",
                on_click=lambda _e: page.run_task(methods.leave_session),
            ),
            ft.Row(
                controls=status_indicators,
                spacing=tokens.SPACE_XS,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Text(
                entry.title,
                size=tokens.FONT_LG,
                weight=ft.FontWeight.BOLD,
                color=theme.text(),
                max_lines=1,
                overflow=ft.TextOverflow.ELLIPSIS,
                tooltip=entry.title,
            ),
            ft.PopupMenuButton(
                icon=ft.Icons.MORE_VERT_ROUNDED,
                icon_size=tokens.ICON_MD,
                tooltip="Terminal actions (theme and zoom are in the menu button)",
                items=[
                    ft.PopupMenuItem(
                        content=ft.Text("Refresh (replay scrollback)"),
                        on_click=_refresh_terminal,
                    ),
                    ft.PopupMenuItem(
                        content=ft.Text("Help & shortcuts"),
                        on_click=lambda _e: _show_help(page, methods),
                    ),
                ],
            ),
        ],
        scroll=ft.ScrollMode.AUTO,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=tokens.SPACE_XS,
    )
    header = ft.Container(
        content=ft.Row(
            controls=[
                ft.Container(content=header_chrome, expand=True, visible=not fullscreen),
                theme_button(lambda: page.run_task(methods.cycle_theme_mode)),
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=theme.surface(),
        padding=ft.Padding(tokens.SPACE_XS, tokens.SPACE_XXS, tokens.SPACE_SM, tokens.SPACE_XXS),
        visible=not fullscreen,
    )

    banner = ft.Container(
        content=pooled_banner_ad(AD_SLOT_TERMINAL, page),
        visible=not fullscreen,
    )

    tabs_row = ft.Container(
        content=ft.Row(
            controls=tab_chips,
            spacing=tokens.SPACE_XS,
            scroll=ft.ScrollMode.AUTO,
        ),
        padding=ft.Padding(tokens.SPACE_XS, 0, tokens.SPACE_SM, tokens.SPACE_XXS),
        visible=not fullscreen,
    )

    controls: list[ft.Control] = [header, banner, tabs_row]
    if mt is not None:
        controls.append(mt)
    else:
        controls.append(
            ft.Container(
                content=ft.Text(
                    "Terminal extension (flet-terminal) is not available in this build.",
                    size=tokens.FONT_SM,
                    color=theme.text_dim(),
                ),
                alignment=ft.Alignment.CENTER,
                expand=True,
            )
        )

    return ft.Column(controls=controls, spacing=tokens.SPACE_XS, expand=True)

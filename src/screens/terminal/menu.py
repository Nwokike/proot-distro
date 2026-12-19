"""Terminal FAB menu and new-session sheet."""

from __future__ import annotations

import re

import flet as ft

from core import theme, tokens
from core.state import state
from screens.terminal.wiring import copy_selection
from screens.terminal_controls import _THEME_PRESETS, _confirm_close, _theme_name

# Scrollback is raw PTY output, so readable copies strip terminal escape sequences.
_ANSI_RE = re.compile(
    r"\x1b\[[0-?]*[ -/]*[@-~]"  # CSI
    r"|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?"  # OSC
    r"|\x1b[=>cNOM78]"  # single-char escapes
)

_THEME_ICONS = {
    "Dracula": ft.Icons.DARK_MODE_ROUNDED,
    "JetBrains Dark": ft.Icons.CODE_ROUNDED,
    "Matrix Green": ft.Icons.GRID_ON_ROUNDED,
    "Colab Light": ft.Icons.LIGHT_MODE_ROUNDED,
}


def strip_ansi(text: str) -> str:
    return _ANSI_RE.sub("", text)


def show_full_output_dialog(page: ft.Page, entry) -> None:
    """Show the full scrollback text and copy it to the clipboard."""
    raw = b"".join(entry.scrollback)
    text = strip_ansi(raw.decode("utf-8", "replace"))
    text = re.sub(r"\n{3,}", "\n\n", text).strip()

    def _copy(_e) -> None:
        from components.snack import show_snack

        # Use the app-wide mounted Clipboard service; a fresh Clipboard() is unmounted and set() fails.
        clipboard = getattr(page, "clipboard", None)
        if clipboard is None:
            show_snack(page, "clipboard unavailable")
            return

        async def _do() -> None:
            await clipboard.set(text)
            show_snack(page, "full output copied to clipboard")

        page.run_task(_do)

    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text(
                f"Full output: {entry.title or entry.key}",
                size=tokens.FONT_LG,
                weight=ft.FontWeight.BOLD,
            ),
            content=ft.Container(
                content=ft.Text(
                    text or "(empty)",
                    font_family=tokens.MONO_FONT,
                    size=tokens.FONT_XXS,
                    selectable=True,
                ),
                width=tokens.DIALOG_WIDTH_LG,
                height=360,
            ),
            actions=[
                ft.FilledButton(
                    f"Copy all ({len(text):,} chars)",
                    icon=ft.Icons.COPY_ALL_ROUNDED,
                    on_click=_copy,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=tokens.RADIUS_PILL)
                    ),
                ),
                ft.TextButton("Close", on_click=lambda _e: page.pop_dialog()),
            ],
        )
    )


def _item(content: str, icon, on_click, checked: bool | None = None) -> ft.PopupMenuItem:
    return ft.PopupMenuItem(content=content, icon=icon, on_click=on_click, checked=checked)


def _header(label: str) -> ft.PopupMenuItem:
    return ft.PopupMenuItem(content=ft.Text(label, weight=ft.FontWeight.BOLD), disabled=True)


def _clear_terminal(entry, mt) -> None:
    """Clear the terminal widget and retained scrollback, then ask the shell to redraw."""
    from screens.terminal_controls import _write

    _write(entry, b"\x0c")
    entry.clear_scrollback()
    if mt is not None:
        mt.clear()


def build_terminal_fab(
    page: ft.Page,
    methods,
    entry,
    manager,
    fullscreen: bool,
    on_toggle_fullscreen,
    on_browse_files,
    on_new_terminal,
) -> ft.FloatingActionButton:
    """The terminal FAB: all session/terminal actions in one overflow menu."""
    mt = entry.mt

    def _mt(fn):
        """Run a widget action only when the terminal exists."""

        def _go(_e):
            if mt is not None:
                fn()

        return _go

    # Explicit entry/default theme takes precedence over the app-mode fallback.
    cur_theme = (
        getattr(entry, "terminal_theme", "")
        or str((getattr(state, "terminal_settings", None) or {}).get("theme") or "")
        or (getattr(mt, "theme_name", None) if mt is not None else "")
        or _theme_name()
    )

    def _set_theme(name: str):
        def _go(_e):
            if mt is not None:
                mt.set_theme(name)
            entry.terminal_theme = name
            state.terminal_settings = {
                **(getattr(state, "terminal_settings", None) or {}),
                "theme": name,
            }
            state.terminal_theme_rev = (getattr(state, "terminal_theme_rev", 0) or 0) + 1
            page.run_task(methods.save_terminal_settings)

        return _go

    items: list[ft.PopupMenuItem] = [
        _item("New Terminal", ft.Icons.ADD_ROUNDED, lambda _e: on_new_terminal()),
        _item(
            "Copy Selection",
            ft.Icons.COPY_ALL_ROUNDED,
            lambda _e: page.run_task(copy_selection, page, mt),
        ),
        _item(
            "Copy Full Output",
            ft.Icons.COPY_ALL_ROUNDED,
            lambda _e: show_full_output_dialog(page, entry),
        ),
        _item("Paste", ft.Icons.CONTENT_PASTE_ROUNDED, _mt(lambda: page.run_task(mt.paste_async))),
        _item(
            "Clear Terminal",
            ft.Icons.CLEAR_ALL_ROUNDED,
            on_click=lambda _e: _clear_terminal(entry, mt),
        ),
        ft.PopupMenuItem(),
        _header("Theme Presets"),
        *[
            _item(name, _THEME_ICONS[name], _set_theme(name), cur_theme == name)
            for name in _THEME_PRESETS
        ],
        ft.PopupMenuItem(),
        _header("Font Size / Zoom"),
        _item("Zoom In", ft.Icons.ADD_ROUNDED, on_click=_mt(lambda: mt.zoom_in())),
        _item("Zoom Out", ft.Icons.REMOVE_ROUNDED, on_click=_mt(lambda: mt.zoom_out())),
        _item("Reset Zoom", ft.Icons.FIT_SCREEN_ROUNDED, on_click=_mt(lambda: mt.reset_zoom())),
        ft.PopupMenuItem(),
        _header("Toggle Options"),
        _item(
            "Cursor Blink",
            ft.Icons.VISIBILITY_ROUNDED,
            on_click=_mt(lambda: mt.toggle_cursor_blink()),
            checked=bool(getattr(getattr(mt, "_terminal", None), "cursor_blink", True)),
        ),
        _item(
            "Search Bar",
            ft.Icons.SEARCH_ROUNDED,
            on_click=_mt(lambda: mt.toggle_search()),
            checked=bool(getattr(mt, "show_search", False)),
        ),
        ft.PopupMenuItem(),
        _item("Browse Files", ft.Icons.FOLDER_OPEN_ROUNDED, on_click=lambda _e: on_browse_files()),
        _item(
            "Start X display (GUI apps here)",
            ft.Icons.DESKTOP_WINDOWS_ROUNDED,
            on_click=lambda _e: page.run_task(methods.start_x_display, entry.key),
        ),
        _item(
            "Help & Shortcuts",
            ft.Icons.HELP_OUTLINE_ROUNDED,
            on_click=lambda _e: _open_help(page, methods),
        ),
        _item(
            "Exit Full Screen" if fullscreen else "Full Screen",
            ft.Icons.FULLSCREEN_EXIT_ROUNDED if fullscreen else ft.Icons.FULLSCREEN_ROUNDED,
            on_click=lambda _e: on_toggle_fullscreen(),
        ),
        _item(
            "Close Shell",
            ft.Icons.CLOSE_ROUNDED,
            on_click=lambda _e: _confirm_close(
                page, methods, entry.key, entry.title or entry.container
            ),
        ),
    ]

    return ft.FloatingActionButton(
        content=ft.PopupMenuButton(
            items=items,
            icon=ft.Icons.MORE_VERT_ROUNDED,
            icon_color=theme.WHITE,
            icon_size=tokens.ICON_MD,
        ),
        bgcolor=theme.primary(),
        mini=True,
        tooltip="Terminal actions",
    )


def _open_help(page: ft.Page, methods) -> None:
    from screens.help import show_help_sheet

    show_help_sheet(page, methods)


def open_new_session_sheet(page: ft.Page, methods, manager) -> None:
    """Show the installed containers available for a new terminal shell."""
    installed = [r.get("name", "") for r in state.containers if r.get("name")]
    if not installed:
        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text("New Terminal", size=tokens.FONT_LG, weight=ft.FontWeight.BOLD),
                content=ft.Text("Install a container first to open a shell.", size=tokens.FONT_SM),
                actions=[ft.TextButton("Close", on_click=lambda _e: page.pop_dialog())],
            )
        )
        return

    def _launch(c: str) -> None:
        page.pop_dialog()
        page.run_task(methods.open_session, c)

    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text(
                "New Terminal",
                size=tokens.FONT_LG,
                weight=ft.FontWeight.BOLD,
            ),
            content=ft.Column(
                controls=[
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.TERMINAL_ROUNDED, color=theme.primary()),
                        title=ft.Text(c, size=tokens.FONT_MD, weight=ft.FontWeight.W_600),
                        subtitle=ft.Text(
                            "opens a second shell on this container"
                            if manager and any(e.container == c for e in manager.entries.values())
                            else "",
                            size=tokens.FONT_XS,
                            color=theme.text_dim(),
                        ),
                        on_click=lambda _e, name=c: _launch(name),
                    )
                    for c in installed
                ],
                spacing=tokens.SPACE_XS,
                tight=True,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[ft.TextButton("Cancel", on_click=lambda _e: page.pop_dialog())],
        )
    )

"""Add or edit a desktop that is not one of the built-in choices."""

from __future__ import annotations

import flet as ft

from components.ui import house_field
from core import theme, tokens
from screens.display_sheets.common import _dialog_height, _sheet_width


def show_custom_desktop_dialog(
    page: ft.Page,
    methods,
    container: str,
    recipe: dict | None = None,
) -> None:
    """Register an already-installed desktop, or install one with a script."""
    existing = dict(recipe or {})
    name = house_field(
        label="Name (optional)",
        hint="Defaults to the start command",
        value=str(existing.get("label") or ""),
    )
    start = house_field(
        label="Start command",
        hint="e.g. startxfce4, i3, openbox-session",
        value=str(existing.get("start_command") or ""),
        autofocus=not existing,
    )
    detect = house_field(
        label="Detect path (optional)",
        hint="e.g. usr/bin/i3",
        value=str(existing.get("detect_path") or ""),
    )
    install = house_field(
        label="Install script (optional)",
        hint="Leave empty if the desktop is already installed",
        value=str(existing.get("install_script") or ""),
        multiline=True,
        min_lines=4,
        max_lines=10,
        text_size=tokens.FONT_XXS,
    )
    primary = ft.FilledButton("Register", on_click=lambda _e: _submit())

    def _payload() -> dict:
        data = {
            "label": (name.value or "").strip(),
            "start_command": (start.value or "").strip(),
            "install_script": (install.value or "").strip(),
            "detect_path": (detect.value or "").strip(),
        }
        if existing.get("id"):
            data["id"] = str(existing["id"])
        return data

    def _script_changed(_e=None) -> None:
        primary.text = "Install" if (install.value or "").strip() else "Register"
        try:
            primary.update()
        except RuntimeError:
            pass

    install.on_change = _script_changed
    _script_changed()

    def _open_terminal(_e=None) -> None:
        page.pop_dialog()
        methods.show_snack(
            "install the desktop in this shell, then come back and add its start command"
        )
        page.run_task(methods.open_session, container)

    def _submit() -> None:
        data = _payload()
        if not data["start_command"]:
            methods.show_snack("enter the start command that launches this desktop")
            return
        script = str(data.get("install_script") or "")

        async def _run() -> None:
            if script:
                recipe_id = await methods.save_desktop_recipe(data)
                if not recipe_id:
                    return
                page.pop_dialog()
                await methods.install_desktop(container, recipe_id, script)
                return
            # Register-only: no package step, the desktop already exists.
            await methods.register_desktop(container, data)
            page.pop_dialog()

        page.run_task(_run)

    advanced = ft.ExpansionTile(
        title=ft.Text(
            "Already installed? Register it. Not installed yet? Install it.",
            size=tokens.FONT_XS,
            weight=ft.FontWeight.W_600,
        ),
        subtitle=ft.Text(
            "Only the start command is required. The name, detect path and install "
            "script are optional.",
            size=tokens.FONT_XXS,
            color=theme.text_dim(),
        ),
        expanded=False,
        controls=[
            detect,
            ft.Text(
                "Detect path lets the app recognize this desktop after a restart, even "
                "if the saved selection is lost.",
                size=tokens.FONT_XXS,
                color=theme.text_dim(),
            ),
            install,
        ],
    )

    dialog = ft.AlertDialog(
        title=ft.Text(
            "Edit desktop" if existing else "Add a desktop",
            size=tokens.FONT_LG,
            weight=ft.FontWeight.BOLD,
        ),
        content=ft.Column(
            [
                ft.Text(
                    "Install the desktop in the terminal first if it is not there yet, "
                    "then enter the command that starts it. The app remembers it for "
                    f"{container} and stops asking you to install a desktop.",
                    size=tokens.FONT_XXS,
                    color=theme.text_dim(),
                ),
                name,
                start,
                ft.Row(
                    [
                        ft.TextButton(
                            "Open a terminal to install it",
                            icon=ft.Icons.TERMINAL_ROUNDED,
                            on_click=_open_terminal,
                        )
                    ],
                    alignment=ft.MainAxisAlignment.START,
                ),
                advanced,
            ],
            spacing=tokens.SPACE_SM,
            tight=True,
            width=_sheet_width(page),
            height=_dialog_height(page),
            scroll=ft.ScrollMode.AUTO,
        ),
        actions=[
            ft.TextButton("Cancel", on_click=lambda _e: page.pop_dialog()),
            primary,
        ],
    )
    page.show_dialog(dialog)

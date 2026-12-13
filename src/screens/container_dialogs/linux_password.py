"""Optional Linux password dialog (blank keeps passwordless sudo)."""

from __future__ import annotations

import flet as ft

from components.ui import house_field
from core import theme, tokens
from screens.container_dialogs.linux_user import ask_new_linux_user
from services import user_service


def ask_linux_password(page: ft.Page, methods, container: str) -> None:
    name = user_service.resolve_user(container)
    if not name or name == "root":

        def _new_user(_e=None) -> None:
            page.pop_dialog()
            ask_new_linux_user(page, methods, container)

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Root has no password to set", size=tokens.FONT_LG),
                content=ft.Text(
                    "Root already has full access and its password is not managed "
                    "by this app. Select a named Linux user on the container card, "
                    "or create one now, to set a password and use sudo.",
                    size=tokens.FONT_SM,
                ),
                actions=[
                    ft.TextButton("Close", on_click=lambda _e: page.pop_dialog()),
                    ft.FilledButton("New Linux user…", on_click=_new_user),
                ],
            )
        )
        return
    password = house_field(
        label="Linux password",
        hint="leave blank for passwordless sudo",
        password=True,
        can_reveal_password=True,
    )
    confirm = house_field(
        label="Confirm password",
        hint="repeat it",
        password=True,
        can_reveal_password=True,
    )

    def _save(_e=None) -> None:
        first = password.value or ""
        if first != (confirm.value or ""):
            methods.show_snack("the passwords do not match")
            return
        page.pop_dialog()
        page.run_task(methods.set_linux_password, container, name, first)

    page.show_dialog(
        ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Linux password: {name}", size=tokens.FONT_LG),
            content=ft.Column(
                controls=[
                    ft.Text(
                        f"Applies to {name} in {container} only. New containers keep "
                        "passwordless sudo unless you set a password there. The app "
                        "does not store this password. With a password, sudo asks for "
                        "it; leave both fields blank for passwordless sudo.",
                        size=tokens.FONT_XS,
                        color=theme.text_dim(),
                    ),
                    password,
                    confirm,
                ],
                spacing=tokens.SPACE_SM,
                tight=True,
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: page.pop_dialog()),
                ft.FilledButton("Save", on_click=_save),
            ],
        )
    )

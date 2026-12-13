"""Create another Linux user in a container, with an optional password."""

from __future__ import annotations

import flet as ft

from components.ui import house_field
from core import theme, tokens
from services import user_service


def ask_new_linux_user(page: ft.Page, methods, container: str) -> None:
    """New-user dialog: username, optional password, always available.

    It explicitly reports whether the configured default user already exists,
    because the old menu only tried to create that one user and answered
    "already exists" when the owner wanted a second account."""
    default = user_service.default_username()
    default_exists = bool(
        default and default != "root" and user_service.user_exists(container, default)
    )
    if default and default != "root":
        status = (
            f"Default user {default} is already created in {container}."
            if default_exists
            else f"Default user {default} is not created in {container} yet."
        )
    else:
        status = "No default Linux user is set; choose any username."

    username = house_field(
        label="Username",
        hint="lowercase letters, digits, _ and - (max 32)",
        value="" if default_exists or default == "root" else default,
    )
    password = house_field(
        label="Linux password (optional)",
        hint="leave blank for passwordless sudo",
        password=True,
        can_reveal_password=True,
    )
    confirm = house_field(
        label="Confirm password",
        hint="repeat it, or leave both blank",
        password=True,
        can_reveal_password=True,
    )

    def _save(_e=None) -> None:
        name = (username.value or "").strip()
        if not name:
            methods.show_snack("enter a username")
            return
        if name == "root":
            methods.show_snack("root already exists; choose a different username")
            return
        if user_service.user_exists(container, name):
            methods.show_snack(f"{name} already exists in {container}; choose another name")
            return
        first = password.value or ""
        if first != (confirm.value or ""):
            methods.show_snack("the passwords do not match")
            return
        page.pop_dialog()
        page.run_task(methods.create_linux_user, container, name, first)

    page.show_dialog(
        ft.AlertDialog(
            modal=True,
            title=ft.Text(f"New Linux user: {container}", size=tokens.FONT_LG),
            content=ft.Column(
                controls=[
                    ft.Text(status, size=tokens.FONT_XS, color=theme.text_dim()),
                    ft.Text(
                        "The user gets its own /home, a login shell and sudo. "
                        "Leave both password fields blank for passwordless sudo. "
                        "A password is stored only inside this container, never by the app.",
                        size=tokens.FONT_XS,
                        color=theme.text_dim(),
                    ),
                    username,
                    password,
                    confirm,
                ],
                spacing=tokens.SPACE_SM,
                tight=True,
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _e: page.pop_dialog()),
                ft.FilledButton("Create user", on_click=_save),
            ],
        )
    )

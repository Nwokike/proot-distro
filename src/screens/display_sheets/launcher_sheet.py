"""The ONE display sheet: run any command on its own display.

One sheet replaced the three partial ones (card launcher, "run one app", "+"
new display). It shows the container's status, the command cell, and the shared
display / login options. A desktop is a command such as startxfce4; the Home
card owns installing one. There is no App | Desktop switch (owner rulings
2026-11-15 and 2026-11-17).

Detected apps and saved presets live on the Display tab, outside this sheet
(owner ruling 2026-11-18), so opening a display never duplicates that list.
"""

from __future__ import annotations

import asyncio

import flet as ft

from components.command_cell import build_command_cell
from core import theme, tokens
from core.state import state
from screens.container_dialogs.shell_options import option_error
from screens.display_settings import build_display_options_panel
from services import proot_service
from services.session_service.login_options import parse_env_bind

from .advanced import _advanced_display_controls
from .common import (
    _dialog_height,
    _sheet_width,
    _status_line,
    _stream_session_log,
)
from .sheet_parts import (
    add_display_options,
    new_preset_dialog,
    run_as_block,
    with_sandbox,
)


def show_display_sheet(page: ft.Page, methods, container: str, caps: dict) -> None:
    """ONE display sheet: run any command on its own display."""
    controller = getattr(page, "_controller", None)
    manager = getattr(controller, "desk_manager", None)
    next_free = manager.next_free_display() if manager is not None else 0
    display_no = {"value": next_free if next_free >= 0 else 0}
    no_sandbox = {"value": False}
    fields: dict = {}
    # Built ONCE: a fresh block per repaint would drop whatever the user typed.
    run_as_control = run_as_block(fields)

    def _start_app_job(ctrl) -> None:
        """Run the cell's command on its own display, streaming its log into the
        cell's OUTPUT panel, exactly like CollabShell's notebook cell. The
        display takes over once it starts."""
        cmd = with_sandbox(ctrl.source().strip(), no_sandbox["value"])
        if not cmd:
            methods.show_snack("enter a command for the app display")
            ctrl.set_running(False)
            return
        opts = _options()
        if opts is None:
            ctrl.set_running(False)
            return
        ctrl.set_running(True)
        ctrl.clear_output()

        async def _job() -> None:
            poll = asyncio.create_task(_stream_session_log(page, ctrl, container))
            try:
                await methods.start_display(container, cmd, display_no["value"], opts or None)
            finally:
                poll.cancel()
            ctrl.set_running(False)
            if state.display_status == "running":
                page.pop_dialog()
            else:
                methods.show_snack(state.display_error or "the display did not start")

        page.run_task(_job)

    _app_cell = build_command_cell(
        page,
        source="",
        hint="command to run on its own display (e.g. python3 app.py)",
        on_run=_start_app_job,
        label="Start",
    )

    def _cell_source() -> str:
        controller_ = _app_cell[1]
        return (controller_.source() if controller_ is not None else "") or ""

    def _save_preset_dialog(_e=None) -> None:
        new_preset_dialog(
            page,
            methods,
            container,
            with_sandbox(_cell_source().strip(), no_sandbox["value"]),
            lambda: None,
        )

    def _persist_app_settings() -> None:
        page.run_task(methods.save_display_settings)

    # ── run ───────────────────────────────────────────────────────────────────
    def _options() -> dict | None:
        """The login/run options, validated against the container first."""
        opts: dict = {}
        user = (fields["user"].value or "").strip()
        if user:
            opts["user"] = user
        work_dir = (fields["work_dir"].value or "").strip()
        if work_dir:
            opts["work_dir"] = work_dir
        env_lines, bind_lines, error = parse_env_bind(fields["env"].value, fields["bind"].value)
        if error:
            methods.show_snack(error)
            return None
        if env_lines:
            opts["env"] = env_lines
        if bind_lines:
            opts["bind"] = bind_lines
        for key in ("shared_tmp", "shared_home", "isolated", "fix_low_ports"):
            if fields[key].value:
                opts[key] = True
        for key in ("hostname", "kernel", "emulator"):
            value = (fields[key].value or "").strip()
            if value:
                opts[key] = value
        users = proot_service.container_users(container)
        problem = option_error(
            container,
            users,
            {
                **opts,
                "user": user or "root",
                # Raw text too: the validator checks host bind paths and env
                # syntax, which only exist in the fields.
                "bind_text": fields["bind"].value,
                "env_text": fields["env"].value,
            },
        )
        if problem:
            methods.show_snack(problem)
            return None
        return opts

    body = ft.Column(
        controls=[
            _status_line((state.display_support or {}).get(container) or {}),
            _app_cell[0],
            ft.Row(
                controls=[
                    ft.Checkbox(
                        label="no sandbox",
                        value=False,
                        label_style=ft.TextStyle(size=tokens.FONT_XS, color=theme.text_dim()),
                        on_change=lambda e: no_sandbox.__setitem__("value", bool(e.control.value)),
                    ),
                    ft.Container(expand=True),
                    ft.TextButton(
                        "Save as preset…",
                        icon=ft.Icons.BOOKMARK_ADD_ROUNDED,
                        on_click=_save_preset_dialog,
                        tooltip="Name this command and keep it for one-tap runs",
                    ),
                ],
                alignment=ft.MainAxisAlignment.START,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            *add_display_options(display_no),
            ft.Text(
                "Screen and window (applies to the running display)",
                size=tokens.FONT_XS,
                color=theme.text_dim(),
            ),
            build_display_options_panel(page, methods, groups=("Output",)),
            _advanced_display_controls(_persist_app_settings),
            run_as_control,
        ],
        spacing=tokens.SPACE_SM,
        tight=True,
        width=_sheet_width(page),
    )

    dlg = ft.AlertDialog(
        title=ft.Text(
            f"Manual display: {container}", size=tokens.FONT_LG, weight=ft.FontWeight.BOLD
        ),
        content=ft.Column(
            controls=[body],
            scroll=ft.ScrollMode.AUTO,
            width=_sheet_width(page),
            height=_dialog_height(page),
        ),
        actions=[ft.TextButton("Close", on_click=lambda _e: page.pop_dialog())],
    )
    page.show_dialog(dlg)

"""Building blocks of the display sheet (kept out of launcher_sheet.py).

`launcher_sheet.py` owns the sheet's state and repaint; these are pure
builders: a display setting pill, the shared display options, the shared
"Run as / advanced" block and the preset form. The native X11 window owns
rendering/input preferences, so the sheet only needs the display number and
the login options.
"""

from __future__ import annotations

import flet as ft

from components.ui import house_field, pill_dropdown
from core import theme, tokens


def with_sandbox(cmd: str, enabled: bool) -> str:
    """Append --no-sandbox once when the per-app backup switch is on."""
    if enabled and "--no-sandbox" not in cmd:
        return f"{cmd} --no-sandbox"
    return cmd


# Chromium/Electron families need the flag when the global env is ignored.
# QtWebEngine's real fix is QTWEBENGINE_DISABLE_SANDBOX (compat_env); the
# checkbox stays as a visible backup for launchers that ignore it.
_SANDBOX_FAMILIES = (
    "chromium",
    "chromium-browser",
    "google-chrome",
    "chrome",
    "electron",
    "brave",
    "code",
    "vscode",
    "cursor",
    "antigravity",
    "zcode",
    "opencode",
    "falkon",
    "qutebrowser",
)


def _real_binary(cmd: str) -> str:
    tokens = (cmd or "").strip().split()
    while tokens and (tokens[0] == "env" or "=" in tokens[0]):
        tokens.pop(0)
    return tokens[0].rsplit("/", 1)[-1].lower() if tokens else ""


def sandbox_default(cmd: str) -> bool:
    """The per-app backup starts on only for Chromium/Electron families."""
    base = _real_binary(cmd)
    return any(base.startswith(family) for family in _SANDBOX_FAMILIES)


def add_display_options(display_no: dict) -> list[ft.Control]:
    """The display number (the ONE place it lives) + the native window note."""
    from services.desk_service import manager as desk_manager

    numbers = range(desk_manager.MAX_DISPLAY_NUMBER + 1)
    return [
        ft.Text("Display options", size=tokens.FONT_XS, color=theme.text_dim()),
        ft.Row(
            controls=[
                pill_dropdown(
                    "Display",
                    ft.Icons.TAG_ROUNDED,
                    [str(n) for n in numbers],
                    str(display_no["value"]),
                    lambda value: display_no.__setitem__("value", int(value or 0)),
                    tooltip="Display number (:N), the key of this session",
                    labels={str(n): f":{n}" for n in numbers},
                ),
            ],
            spacing=tokens.SPACE_SM,
            wrap=True,
        ),
        ft.Text(
            "Each individual display has its own number and screen options.",
            size=tokens.FONT_XXS,
            color=theme.text_dim(),
        ),
    ]


def run_as_block(fields: dict) -> ft.Control:
    """The login/run options (upstream `pd login` flags)."""

    def _field(key: str, label: str, hint: str = "", multiline: bool = False) -> ft.TextField:
        tf = house_field(label=label, hint=hint, multiline=multiline, text_size=tokens.FONT_XS)
        fields[key] = tf
        return tf

    def _toggle(key: str, label: str) -> ft.Control:
        sw = ft.Switch(value=False, scale=tokens.SWITCH_SCALE)
        fields[key] = sw
        return ft.Row(
            controls=[ft.Text(label, size=tokens.FONT_XS, color=theme.text()), sw],
            spacing=tokens.SPACE_XXS,
            tight=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    fields["user"] = house_field(
        label="User (-u)",
        hint="root",
        text_size=tokens.FONT_XS,
        dense=True,
    )
    return ft.ExpansionTile(
        title=ft.Text("Run as / advanced", size=tokens.FONT_SM, weight=ft.FontWeight.W_600),
        subtitle=ft.Text(
            "User, work dir, env, binds, hostname, kernel, emulator and isolation, "
            "as proot-distro login flags applied to this display.",
            size=tokens.FONT_XXS,
            color=theme.text_dim(),
        ),
        expanded=False,
        controls=[
            fields["user"],
            _field("work_dir", "Work dir (-w)", "/root"),
            _field("env", "Env (-e VAR=VALUE)", "one per line", multiline=True),
            _field("bind", "Bind (-b HOST[:GUEST])", "one per line", multiline=True),
            _field("hostname", "Hostname (--hostname)", "guest hostname"),
            _field("kernel", "Kernel release (--kernel)", "uname -r string"),
            _field("emulator", "Emulator (--emulator PATH)", "qemu-user path (foreign arch)"),
            _toggle("shared_tmp", "Shared tmp"),
            _toggle("shared_home", "Shared home"),
            _toggle("isolated", "Isolated"),
            _toggle("fix_low_ports", "Fix low ports"),
        ],
    )


def new_preset_dialog(page: ft.Page, methods, container: str, default_cmd: str, on_saved) -> None:
    """The preset form: what to run, what to call it, and its own options."""
    name_field = house_field(label="Display name", hint="e.g. My editor")
    cmd_field = house_field(label="Command", hint="e.g. gvim ~/notes.txt", value=default_cmd)
    work_field = house_field(label="Work dir (optional)", hint="/root")
    env_field = house_field(label="Env (optional)", hint="one KEY=VALUE per line", multiline=True)

    async def _save(_ev=None) -> None:
        page.pop_dialog()
        env_lines = [line.strip() for line in (env_field.value or "").splitlines() if line.strip()]
        await methods.save_app_preset(
            {
                "name": name_field.value or "",
                "cmd": cmd_field.value or "",
                "container": container,
                "work_dir": work_field.value or "",
                "env": env_lines,
            }
        )
        on_saved()

    page.show_dialog(
        ft.AlertDialog(
            title=ft.Text("New preset", size=tokens.FONT_LG, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                controls=[name_field, cmd_field, work_field, env_field],
                spacing=tokens.SPACE_XS,
                tight=True,
                width=min(tokens.DIALOG_WIDTH, 420),
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda _ev: page.pop_dialog()),
                ft.FilledButton("Save", on_click=lambda _ev: page.run_task(_save)),
            ],
        )
    )

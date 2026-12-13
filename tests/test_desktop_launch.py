"""Desktop-entry command expansion and app-display lifetime."""

from __future__ import annotations

import io
import shlex
from pathlib import Path

from services.desk_service.manager import DeskManager
from services.desk_service.models import DeskSession, DeskStatus
from services.proot_service import _queries
from services.proot_service._desktop_apps import (
    desktop_exec,
    terminal_command,
    terminal_launcher,
)


def test_exec_preserves_quotes_and_drops_field_codes():
    assert desktop_exec('foo "bar baz" %U') == shlex.join(["foo", "bar baz"])
    assert desktop_exec("foo %U %F") == "foo"
    assert desktop_exec("foo %%") == "foo %"
    # An embedded code is left alone exactly as the old list did.
    assert desktop_exec("foo --file=%f") == "foo --file=%f"


def test_terminal_wrap_uses_the_terminal_convention(tmp_path):
    (tmp_path / "usr/bin").mkdir(parents=True)
    (tmp_path / "usr/bin/xfce4-terminal").write_text("#!/bin/sh\n")
    (tmp_path / "usr/bin/xterm").write_text("#!/bin/sh\n")
    terminal = terminal_launcher(tmp_path)
    assert terminal == ("/usr/bin/xfce4-terminal", "string")
    assert terminal_command("htop", terminal).startswith("/usr/bin/xfce4-terminal -e ")
    assert "sh -c" in terminal_command("htop", terminal)
    assert terminal_command("htop", ("/usr/bin/xterm", "argv")) == "/usr/bin/xterm -e sh -c htop"


def _desktop(folder: Path, name: str, body: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(body, encoding="utf-8")


def test_hidden_and_terminal_apps_are_handled(tmp_path, monkeypatch):
    root = tmp_path / "rootfs"
    apps = root / "usr/share/applications"
    _desktop(
        apps,
        "quoted.desktop",
        '[Desktop Entry]\nType=Application\nName=Quoted\nExec=foo "a b" %U\n',
    )
    _desktop(
        apps,
        "hidden.desktop",
        "[Desktop Entry]\nType=Application\nName=Hidden\nHidden=true\nExec=hidden\n",
    )
    _desktop(
        apps,
        "cli.desktop",
        "[Desktop Entry]\nType=Application\nName=Cli\nTerminal=true\nExec=htop\n",
    )
    (root / "usr/bin").mkdir(parents=True)
    (root / "usr/bin/xfce4-terminal").write_text("#!/bin/sh\n")
    monkeypatch.setattr(_queries, "container_rootfs", lambda _container: root)
    _queries.clear_icon_index()

    found = {app["label"]: app["cmd"] for app in _queries.guest_desktop_apps("manjaro")}

    assert found["Quoted"] == shlex.join(["foo", "a b"])
    assert "Hidden" not in found
    assert found["Cli"].startswith("/usr/bin/xfce4-terminal -e ")


def test_xfce_preferred_app_stubs_and_bad_entries_are_filtered(tmp_path, monkeypatch):
    root = tmp_path / "rootfs"
    apps = root / "usr/share/applications"
    for name, label, exec_line in (
        ("web.desktop", "Web Browser", "exo-open --launch WebBrowser %u"),
        ("files.desktop", "File Manager", "exo-open --launch FileManager %u"),
        ("term.desktop", "Terminal Emulator", "exo-open --launch TerminalEmulator"),
    ):
        _desktop(
            apps,
            name,
            f"[Desktop Entry]\nType=Application\nName={label}\n"
            f"Exec={exec_line}\nOnlyShowIn=XFCE;\nX-AppStream-Ignore=True\n",
        )
    _desktop(
        apps,
        "only.desktop",
        "[Desktop Entry]\nType=Application\nName=Only\nOnlyShowIn=GNOME;\nExec=only\n",
    )
    _desktop(
        apps,
        "missing.desktop",
        "[Desktop Entry]\nType=Application\nName=Missing\nTryExec=/usr/bin/missing\nExec=missing\n",
    )
    _desktop(
        apps,
        "real.desktop",
        "[Desktop Entry]\nType=Application\nName=Thunar\nExec=thunar %U\n",
    )
    (root / "usr/bin").mkdir(parents=True)
    (root / "usr/bin/thunar").write_text("#!/bin/sh\n")
    (root / "usr/bin/present").write_text("#!/bin/sh\n")
    _desktop(
        apps,
        "present.desktop",
        "[Desktop Entry]\nType=Application\nName=Present\nTryExec=/usr/bin/present\nExec=present\n",
    )
    monkeypatch.setattr(_queries, "container_rootfs", lambda _container: root)
    _queries.clear_icon_index()

    found = {app["label"] for app in _queries.guest_desktop_apps("manjaro")}

    assert found == {"Thunar", "Present"}


class _ExitedProcess:
    stdout = io.BytesIO(b"[app] started\n")
    returncode = 0
    pid = 900001

    def poll(self) -> int:
        return 0


def test_exit_zero_closes_the_display_and_logs_the_reason():
    manager = DeskManager()
    session = DeskSession(
        container="manjaro",
        key="manjaro:0",
        status=DeskStatus.RUNNING,
        tag="manjaro-0",
    )

    manager._read_logs(session, _ExitedProcess(), "guest")

    assert session.status is DeskStatus.IDLE
    assert any("closing the display" in line for line in session.log_tail)

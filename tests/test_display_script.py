"""The generated guest script must be valid shell."""

from __future__ import annotations

import subprocess

from services.desk_service.script import build_guest_script


def test_guest_script_with_notifications_parses() -> None:
    script = build_guest_script(display=0, pulse=True, notifications=True, app_command="true")
    subprocess.run(["/bin/sh", "-n"], input=script, text=True, check=True)


def test_guest_script_without_notifications_parses() -> None:
    script = build_guest_script(
        display=1, pulse=False, notifications=False, app_command="sh -c 'echo ok'"
    )
    subprocess.run(["/bin/sh", "-n"], input=script, text=True, check=True)

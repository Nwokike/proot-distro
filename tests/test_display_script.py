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


def test_desktop_script_rebuilds_the_icon_cache() -> None:
    for command in ("startxfce4", "startlxqt"):
        script = build_guest_script(display=0, app_command=command)
        subprocess.run(["/bin/sh", "-n"], input=script, text=True, check=True)
        assert "gtk-update-icon-cache -q -t" in script
        assert "update-mime-database" in script
        assert "gdk-pixbuf-query-loaders" in script
        assert "xfconf-query -c xfwm4 -p /general/use_compositing -s false" in script


def test_single_app_starts_a_fullscreen_window_manager() -> None:
    script = build_guest_script(display=0, single_app=True, app_command="chromium")
    subprocess.run(["/bin/sh", "-n"], input=script, text=True, check=True)
    assert "openbox" in script and "<maximized>yes</maximized>" in script
    desktop = build_guest_script(display=0, single_app=False, app_command="startxfce4")
    assert "openbox" not in desktop

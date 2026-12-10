"""The proot compatibility environment (Electron/Firefox sandboxes)."""

from __future__ import annotations

from services import compat_env
from services.desk_service.display_env import guest_display_env


def test_electron_and_firefox_switches_are_global():
    env = compat_env.PROOT_COMPAT_ENV
    assert env["ELECTRON_DISABLE_SANDBOX"] == "1"
    assert env["MOZ_DISABLE_CONTENT_SANDBOX"] == "1"
    assert env["MOZ_DISABLE_RDD_SANDBOX"] == "1"
    assert env["MOZ_FAKE_NO_SANDBOX"] == "1"
    assert env["LIBGL_ALWAYS_SOFTWARE"] == "1"
    assert env["GDK_BACKEND"] == "x11"
    assert env["QT_QPA_PLATFORM"] == "xcb"
    assert env["MOZ_ENABLE_WAYLAND"] == "0"
    assert "--no-sandbox" in env["CHROMIUM_FLAGS"]
    assert "--no-sandbox" in env["CHROMIUM_USER_FLAGS"]  # Alpine launcher
    assert env["GLYCIN_DISABLE_SANDBOX"] == "i-know-the-risks"  # Alpine XFCE icons


def test_display_env_carries_compat():
    env = guest_display_env(0)
    assert env["DISPLAY"] == ":0"
    assert env["ELECTRON_DISABLE_SANDBOX"] == "1"
    assert env["MOZ_FAKE_NO_SANDBOX"] == "1"
    assert env["LIBGL_ALWAYS_SOFTWARE"] == "1"
    assert env["GLYCIN_DISABLE_SANDBOX"] == "i-know-the-risks"


def test_existing_xfce_gets_runtime_fixes(tmp_path):
    from services import desktop_repairs

    rootfs = tmp_path / "rootfs"
    (rootfs / "usr" / "bin").mkdir(parents=True)
    (rootfs / "usr" / "bin" / "startxfce4").write_text("", encoding="utf-8")
    autostart = rootfs / "etc" / "xdg" / "autostart"
    autostart.mkdir(parents=True)
    broken = autostart / "xfce4-power-manager.desktop"
    broken.write_text("[Desktop Entry]\n", encoding="utf-8")

    desktop_repairs.prepare_runtime(rootfs)

    assert not broken.exists()
    assert (autostart / "xfce4-power-manager.desktop.disabled-by-proot").is_file()
    xfwm = rootfs / "etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml"
    assert "use_compositing" in xfwm.read_text(encoding="utf-8")
    assert 'value="false"' in xfwm.read_text(encoding="utf-8")


def test_prepare_runtime_repoints_a_snap_browser_alternative(tmp_path):
    import os

    from services import desktop_repairs

    rootfs = tmp_path / "rootfs"
    (rootfs / "usr/lib/firefox").mkdir(parents=True)
    (rootfs / "usr/lib/firefox/firefox").write_text("", encoding="utf-8")
    (rootfs / "usr/bin").mkdir(parents=True)
    (rootfs / "usr/bin/firefox").write_text(
        "#!/bin/sh\necho requires the firefox snap\n", encoding="utf-8"
    )
    alternatives = rootfs / "etc/alternatives"
    alternatives.mkdir(parents=True)
    link = alternatives / "x-www-browser"
    link.symlink_to("/usr/bin/firefox")

    desktop_repairs.prepare_runtime(rootfs)

    assert os.readlink(link) == "/usr/lib/firefox/firefox"


def test_profile_script_is_idempotent(tmp_path):
    path = compat_env.ensure_profile_script(tmp_path)
    assert path is not None
    text = path.read_text(encoding="utf-8")
    assert "ELECTRON_DISABLE_SANDBOX=1" in text
    compat_env.ensure_profile_script(tmp_path)
    assert path.read_text(encoding="utf-8") == text

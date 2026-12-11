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
    assert env["QTWEBENGINE_DISABLE_SANDBOX"] == "1"
    assert "--no-sandbox" in env["QTWEBENGINE_CHROMIUM_FLAGS"]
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


def test_prepare_runtime_removes_only_our_legacy_mozilla_repo(tmp_path):
    from services import desktop_repairs

    rootfs = tmp_path / "rootfs"
    sources = rootfs / "etc/apt/sources.list.d/mozilla.sources"
    keyring = rootfs / "etc/apt/keyrings/packages.mozilla.org.asc"
    prefs = rootfs / "etc/apt/preferences.d/mozilla"
    for path in (sources, keyring, prefs):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("URIs: https://packages.mozilla.org/apt\n", encoding="utf-8")

    desktop_repairs.prepare_runtime(rootfs)

    assert not sources.exists()
    assert not keyring.exists()
    assert not prefs.exists()

    # A user's own Mozilla repo (different sources file content) is untouched
    # by the cleanup, but this exact file is clearly ours.
    other = rootfs / "etc/apt/sources.list.d/mozilla.sources"
    other.parent.mkdir(parents=True, exist_ok=True)
    other.write_text("deb https://example.com/foo stable main\n", encoding="utf-8")
    desktop_repairs.prepare_runtime(rootfs)
    assert other.is_file()


def test_sandbox_helpers_cover_chromium_electron_and_qtwebengine():
    from screens.display_sheets.sheet_parts import sandbox_default, with_sandbox

    for cmd in (
        "chromium --foo",
        "code --new-window",
        "/usr/bin/google-chrome %U",
        "falkon",
        "qutebrowser",
    ):
        assert sandbox_default(cmd) is True, cmd
    assert sandbox_default("xterm") is False
    assert sandbox_default("org.xfce.mousepad") is False
    assert with_sandbox("chromium", True) == "chromium --no-sandbox"
    assert with_sandbox("chromium --no-sandbox", True) == "chromium --no-sandbox"
    assert with_sandbox("xterm", False) == "xterm"


def test_builtins_can_be_overridden_and_removed(tmp_path):
    from services.desk_service.script import build_guest_script

    try:
        compat_env.configure({"CHROMIUM_FLAGS": "--custom"}, [])
        env = compat_env.effective_env()
        assert env["CHROMIUM_FLAGS"] == "--custom"
        assert "ELECTRON_DISABLE_SANDBOX" in env

        compat_env.configure({"FOO": "bar"}, ["GDK_BACKEND"])
        exports = compat_env.exports()
        assert "export FOO=bar" in exports
        assert "GDK_BACKEND" not in exports

        script = build_guest_script(display=0, app_command="foo")
        assert "export FOO=bar" in script
        assert "GDK_BACKEND" not in script

        profile = compat_env.ensure_profile_script(tmp_path)
        assert profile is not None
        text = profile.read_text(encoding="utf-8")
        assert "export FOO=bar" in text
        assert "GDK_BACKEND" not in text
    finally:
        compat_env.configure({}, [])


def test_display_owned_values_win_over_user_overrides():
    from services.desk_service.script import build_guest_script

    try:
        compat_env.configure(
            {
                "DISPLAY": ":99",
                "PULSE_SERVER": "10.0.0.1:1",
                "DBUS_SESSION_BUS_ADDRESS": "unix:path=/tmp/user-bus",
            },
            [],
        )
        env = guest_display_env(3)
        assert env["DISPLAY"] == ":3"
        assert env["PULSE_SERVER"].endswith(":4713")
        assert env["DBUS_SESSION_BUS_ADDRESS"].endswith("bus-3")

        script = build_guest_script(display=3, app_command="foo")
        assert script.index("export DISPLAY=:99") < script.index("export DISPLAY=:3")
        assert 'export DBUS_SESSION_BUS_ADDRESS="unix:path=/tmp/x11/bus-3"' in script
    finally:
        compat_env.configure({}, [])


def test_chromium_dropin_follows_the_removed_builtin(tmp_path):
    folder = tmp_path / "etc/chromium.d"
    folder.mkdir(parents=True)
    try:
        compat_env.configure({}, [])
        target = compat_env.ensure_chromium_dropin(tmp_path)
        assert target is not None and target.is_file()

        compat_env.configure({}, ["CHROMIUM_FLAGS"])
        assert compat_env.ensure_chromium_dropin(tmp_path) is None
        assert not target.exists()
    finally:
        compat_env.configure({}, [])

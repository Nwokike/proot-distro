"""Minimal desktop provisioning uses verified package-manager names."""

from __future__ import annotations

from services.desk_service import provision


def _caps(distro: str, like: str = "", pm: str = "") -> dict:
    caps = {"os": {"distro_id": distro, "distro_like": like}}
    if pm:
        caps["pm"] = pm
    return caps


def test_debian_xfce_script_is_minimal_and_has_no_guest_x_server():
    script = provision.install_script(_caps("debian"), "xfce")

    assert "apt-get install" in script
    assert "xfce4" in script and "xfce4-terminal" in script and "thunar" in script
    assert "dbus-x11" in script and "firefox-esr" in script
    assert "gdk-pixbuf-query-loaders" in script and "fc-cache -f" in script
    assert "Xvfb" not in script and "xauth" not in script
    assert "1280x1024" not in script


def test_ubuntu_uses_mozilla_firefox_not_a_snap_or_epiphany():
    script = provision.install_script(_caps("ubuntu"), "xfce")
    assert "firefox" in script
    assert "epiphany" not in script


def test_mozilla_repo_files_are_written_into_the_rootfs(tmp_path):
    provision.write_mozilla_repo(tmp_path, b"-----BEGIN PGP PUBLIC KEY BLOCK-----\n")

    key = tmp_path / "etc" / "apt" / "keyrings" / "packages.mozilla.org.asc"
    sources = tmp_path / "etc" / "apt" / "sources.list.d" / "mozilla.sources"
    prefs = tmp_path / "etc" / "apt" / "preferences.d" / "mozilla"
    assert key.read_bytes().startswith(b"-----BEGIN PGP PUBLIC KEY BLOCK-----")
    assert "packages.mozilla.org" in sources.read_text(encoding="utf-8")
    assert "Pin: origin packages.mozilla.org" in prefs.read_text(encoding="utf-8")


def test_desktop_setup_hides_broken_autostart_entries():
    script = provision.install_script(_caps("debian"), "xfce")
    assert "Hidden=true" in script
    assert "99-proot-phone.js" in script
    assert "caja" not in script


def test_fedora_has_dbus_tools_and_x11_launch_support():
    script = provision.install_script(_caps("fedora"), "xfce")

    assert "dbus-daemon" in script and "dbus-tools" in script
    assert "dbus-x11" in script  # dbus-launch for the XFCE session
    assert "xfce4-settings" in script and "firefox" in script


def test_package_manager_options_are_in_the_right_position():
    from services import desktop_setup

    zypper_install = desktop_setup.PM_INSTALL["zypper"]
    assert "--auto-agree-with-licenses" not in zypper_install
    zypper_simulate = desktop_setup.PM_SIMULATE["zypper"]
    assert zypper_simulate.index("install") < zypper_simulate.index("--dry-run")
    assert "--no-install-recommends" in desktop_setup.PM_SIMULATE["apt-get"]


def test_fedora_lxqt_uses_packages_that_exist():
    script = provision.install_script(_caps("fedora"), "lxqt")
    assert "lxqt-x11-session" not in script
    assert "lxqt-menu-data" in script and "qt6-qtsvg" in script


def test_tumbleweed_and_leap_use_their_real_dbus_and_thunar_names():
    tumbleweed = provision.install_script(_caps("opensuse-tumbleweed", "suse", "zypper"), "xfce")
    assert "dbus-1-daemon" in tumbleweed and "dbus-1-x11" not in tumbleweed
    assert " thunar " in tumbleweed or " thunar\n" in tumbleweed
    leap = provision.install_script(_caps("opensuse-leap", "suse", "zypper"), "xfce")
    assert "dbus-1-x11" in leap and "dbus-1-daemon" not in leap
    assert " thunar " in leap or " thunar\n" in leap


def test_desktops_install_the_icon_cache_and_xrdb():
    xfce = provision.install_script(_caps("debian"), "xfce")
    assert "hicolor-icon-theme" in xfce
    assert "gtk-update-icon-cache" in xfce and "x11-xserver-utils" in xfce
    assert "gtk-update-icon-cache -f -t" in xfce
    lxqt = provision.install_script(_caps("debian"), "lxqt")
    assert "lxqt-menu-data" in lxqt and "libqt6svg6" in lxqt


def test_supported_desktops_follow_the_package_manager():
    assert provision.supported_desktops(_caps("debian")) == ("xfce", "lxqt")
    assert provision.supported_desktops(_caps("alpine")) == ("xfce", "lxqt")
    assert provision.package_manager_for(_caps("ubuntu", "debian")) == "apt-get"
    assert provision.unsupported_reason(_caps("unknown")) is not None


def test_probe_error_is_reported_as_a_probe_error():
    reason = provision.unsupported_reason({"error": "rootfs disappeared"})
    assert reason == "Could not inspect this container: rootfs disappeared"


def test_void_uses_xbps():
    script = provision.install_script(_caps("void"), "xfce")

    assert "xbps-install" in script
    assert "xfce4-session" in script


def test_edited_script_is_used_verbatim():
    script = provision.install_script(
        _caps("debian"), "xfce", edited_script="apt-get install my-desktop\n"
    )
    assert script == "apt-get install my-desktop\n"


def test_exact_size_parses_a_nonzero_dnf_dry_run(monkeypatch):
    """`dnf --assumeno` exits nonzero after printing the real sizes."""
    import asyncio

    from services import session_service

    monkeypatch.setattr(
        provision, "size_command", lambda _caps, _desktop: "dnf --assumeno install x"
    )
    monkeypatch.setattr(
        session_service,
        "command_capture",
        lambda *_args, **_kwargs: {
            "ok": False,
            "timed_out": False,
            "output": "Total download size: 100 M\nInstalled size: 250 M",
        },
    )
    result = asyncio.run(provision.estimate_desktop_size("fedora", {}, "xfce"))
    assert result == {"download_mb": 100, "installed_mb": 250}


def test_size_command_is_available_for_known_families():
    assert "apt-get -s" in (provision.size_command(_caps("debian"), "xfce") or "")
    assert provision.size_command(_caps("unknown"), "xfce") is None


def test_size_parsers_read_the_package_manager_summary():
    apt = (
        "Need to get 123 MB of archives.\n"
        "After this operation, 456 MB of additional disk space will be used."
    )
    assert provision.parse_size_output("apt-get -s install x", apt) == {
        "download_mb": 123,
        "installed_mb": 456,
    }
    dnf = "Total download size: 100 M\nInstalled size: 250 M"
    assert provision.parse_size_output("dnf --assumeno install x", dnf) == {
        "download_mb": 100,
        "installed_mb": 250,
    }
    zypper = (
        "Overall download size: 1.5 GiB.\nAfter the operation, additional 2.5 GiB will be used."
    )
    assert provision.parse_size_output("zypper --dry-run install x", zypper) == {
        "download_mb": 1536,
        "installed_mb": 2560,
    }
    # pacman/apk dry-runs do not print a reliable delta we can call exact.
    assert provision.parse_size_output("pacman -Sp x", "xfce4 1048576\n") == {
        "download_mb": None,
        "installed_mb": None,
    }
    assert provision.parse_size_output("apk add --simulate x", "OK: 246 MiB in 87 packages") == {
        "download_mb": None,
        "installed_mb": None,
    }
    assert provision.parse_size_output(
        "apt-get -s install x", "0 upgraded, 0 newly installed, 0 to remove."
    ) == {"download_mb": 0, "installed_mb": 0}

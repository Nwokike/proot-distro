"""Minimal desktop provisioning uses verified package-manager names."""

from __future__ import annotations

import pytest

from services.desk_service import provision


@pytest.fixture(autouse=True)
def _reset_provision_gate():
    with provision._STATE_LOCK:
        provision._OP_LOCKS.clear()
        provision._ACTIVE_ESTIMATES.clear()
        provision._INSTALLING.clear()
    yield
    with provision._STATE_LOCK:
        provision._OP_LOCKS.clear()
        provision._ACTIVE_ESTIMATES.clear()
        provision._INSTALLING.clear()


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
    assert "--allow-downgrades" in script
    assert "1:1snap1" in script
    assert "dpkg --purge --force-depends" in script
    assert "apt-cache policy firefox" in script
    assert "Mozilla Firefox" in script
    assert "epiphany-browser" in script
    assert "update-alternatives --set x-www-browser" in script
    assert "update-alternatives --set www-browser" in script


def test_mozilla_repo_files_are_written_into_the_rootfs(tmp_path):
    provision.write_mozilla_repo(tmp_path, b"-----BEGIN PGP PUBLIC KEY BLOCK-----\n")

    key = tmp_path / "etc" / "apt" / "keyrings" / "packages.mozilla.org.asc"
    sources = tmp_path / "etc" / "apt" / "sources.list.d" / "mozilla.sources"
    prefs = tmp_path / "etc" / "apt" / "preferences.d" / "mozilla"
    assert key.read_bytes().startswith(b"-----BEGIN PGP PUBLIC KEY BLOCK-----")
    assert "packages.mozilla.org" in sources.read_text(encoding="utf-8")
    text = prefs.read_text(encoding="utf-8")
    assert "Pin: origin packages.mozilla.org" in text
    assert "Pin-Priority: 1001" in text
    assert "Pin: release o=Ubuntu" in text
    assert "Pin-Priority: -1" in text


def test_ensure_mozilla_repo_repairs_an_old_positive_only_pin(tmp_path):
    provision.write_mozilla_repo(tmp_path, b"-----BEGIN PGP PUBLIC KEY BLOCK-----\n")
    prefs = tmp_path / "etc" / "apt" / "preferences.d" / "mozilla"
    prefs.write_text(
        "Package: *\nPin: origin packages.mozilla.org\nPin-Priority: 1000\n",
        encoding="utf-8",
    )
    caps = _caps("ubuntu", "debian", "apt-get")
    caps["rootfs"] = str(tmp_path)

    assert provision._ensure_mozilla_repo(caps) is True
    text = prefs.read_text(encoding="utf-8")
    assert "Pin: release o=Ubuntu" in text and "Pin-Priority: -1" in text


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
    assert "dbus-1-daemon" in leap and "dbus-1-x11" in leap
    assert " thunar " in leap or " thunar\n" in leap


def test_prepare_runtime_repairs_empty_machine_id(tmp_path):
    from services import desktop_repairs

    rootfs = tmp_path / "rootfs"
    (rootfs / "etc").mkdir(parents=True)
    (rootfs / "var/lib/dbus").mkdir(parents=True)
    (rootfs / "etc/machine-id").write_text("", encoding="utf-8")
    (rootfs / "var/lib/dbus/machine-id").write_text("", encoding="utf-8")

    desktop_repairs.prepare_runtime(rootfs)

    for name in ("etc/machine-id", "var/lib/dbus/machine-id"):
        value = (rootfs / name).read_text(encoding="utf-8").strip()
        assert len(value) == 32
        int(value, 16)


def test_xfce_install_drops_the_two_broken_panel_plugins():
    xfce = provision.install_script(_caps("debian"), "xfce")
    assert "xfce4-pulseaudio-plugin" in xfce and "xfce4-power-manager" in xfce
    lxqt = provision.install_script(_caps("debian"), "lxqt")
    assert "xfce4-pulseaudio-plugin" not in lxqt


def test_strip_xfce_panel_plugins_removes_entries_and_ids(tmp_path):
    import xml.etree.ElementTree as ET

    from services import desktop_repairs

    rootfs = tmp_path / "rootfs"
    (rootfs / "usr/bin").mkdir(parents=True)
    (rootfs / "usr/bin/startxfce4").write_text("", encoding="utf-8")
    panel = rootfs / "etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml"
    panel.parent.mkdir(parents=True)
    panel.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-panel" version="1.0">
  <property name="panels" type="array">
    <property name="panel-1" type="empty">
      <property name="plugin-ids" type="array">
        <value type="int" value="1"/>
        <value type="int" value="2"/>
        <value type="int" value="3"/>
        <value type="int" value="4"/>
      </property>
    </property>
  </property>
  <property name="plugins" type="empty">
    <property name="plugin-1" type="string" value="applicationsmenu"/>
    <property name="plugin-2" type="string" value="tasklist"/>
    <property name="plugin-3" type="string" value="pulseaudio"/>
    <property name="plugin-4" type="string" value="power-manager-plugin"/>
  </property>
</channel>
""",
        encoding="utf-8",
    )

    desktop_repairs.prepare_runtime(rootfs)

    root = ET.parse(panel).getroot()  # noqa: S314 - test fixture
    values = {
        child.get("value")
        for prop in root.iter("property")
        if prop.get("name") == "plugins"
        for child in prop
    }
    assert values == {"applicationsmenu", "tasklist"}
    ids = {
        value.get("value")
        for prop in root.iter("property")
        if prop.get("name") == "plugin-ids"
        for value in prop
    }
    assert ids == {"1", "2"}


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


def test_alpine_xfce_is_available_and_installs():
    from services import desktop_catalog

    assert desktop_catalog.available(desktop_catalog.XFCE, "apk") is True
    script = provision.install_script(_caps("alpine"), "xfce")
    assert "apk add" in script and "xfce4-session" in script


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
    # pacman's print mode takes db.lck; apk gives no reliable delta.
    assert provision.size_command(_caps("arch"), "xfce") is None
    assert provision.size_command(_caps("alpine"), "lxqt") is None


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


def test_size_checks_for_one_container_are_serialized(monkeypatch):
    import asyncio
    import threading
    import time

    from services import session_service

    active = 0
    peak = 0
    guard = threading.Lock()

    def fake_capture(*_args, **_kwargs):
        nonlocal active, peak
        with guard:
            active += 1
            peak = max(peak, active)
        time.sleep(0.08)
        with guard:
            active -= 1
        return {
            "ok": True,
            "timed_out": False,
            "returncode": 0,
            "output": "Need to get 10 MB of archives.\n"
            "After this operation, 20 MB of additional disk space will be used.",
        }

    monkeypatch.setattr(session_service, "command_capture", fake_capture)

    async def run():
        return await asyncio.gather(
            provision.estimate_desktop_size("gate-one", _caps("debian"), "xfce"),
            provision.estimate_desktop_size("gate-one", _caps("debian"), "lxqt"),
        )

    asyncio.run(run())
    assert peak == 1


def test_size_checks_for_different_containers_stay_parallel(monkeypatch):
    import asyncio
    import threading
    import time

    from services import session_service

    active = 0
    peak = 0
    guard = threading.Lock()

    def fake_capture(*_args, **_kwargs):
        nonlocal active, peak
        with guard:
            active += 1
            peak = max(peak, active)
        time.sleep(0.08)
        with guard:
            active -= 1
        return {
            "ok": True,
            "timed_out": False,
            "returncode": 0,
            "output": "Need to get 10 MB of archives.\n"
            "After this operation, 20 MB of additional disk space will be used.",
        }

    monkeypatch.setattr(session_service, "command_capture", fake_capture)

    async def run():
        return await asyncio.gather(
            provision.estimate_desktop_size("gate-a", _caps("debian"), "xfce"),
            provision.estimate_desktop_size("gate-b", _caps("debian"), "xfce"),
        )

    asyncio.run(run())
    assert peak == 2


def test_install_cancels_the_size_check_before_it_starts(monkeypatch):
    import asyncio
    import threading

    from services import session_service

    started = threading.Event()
    stopped = threading.Event()
    order: list[str] = []

    class FakeSession:
        def stop(self):
            stopped.set()

    def fake_capture(_container, command, *_args, **kwargs):
        script = command[-1]
        if "apt-get -s" in script:
            kwargs["on_start"](FakeSession())
            started.set()
            assert stopped.wait(2.0)
            order.append("size-check")
            return {"ok": False, "timed_out": False, "returncode": None, "output": ""}
        order.append("install")
        return {"ok": True, "timed_out": False, "returncode": 0, "output": "ready"}

    monkeypatch.setattr(session_service, "command_capture", fake_capture)

    async def run():
        task = asyncio.create_task(
            provision.estimate_desktop_size("gate-race", _caps("debian"), "xfce")
        )
        assert await asyncio.to_thread(started.wait, 2.0)
        result = await provision.install("gate-race", _caps("debian"), "xfce", edited_script="true")
        await task
        return result

    assert asyncio.run(run())["ok"] is True
    assert order == ["size-check", "install"]


def test_size_check_aborts_while_an_install_is_pending(monkeypatch):
    import asyncio

    from services import session_service

    calls: list[int] = []
    monkeypatch.setattr(
        session_service,
        "command_capture",
        lambda *_args, **_kwargs: calls.append(1) or {},
    )

    provision._begin_install("gate-pending")
    try:
        assert (
            asyncio.run(provision.estimate_desktop_size("gate-pending", _caps("debian"), "xfce"))
            is None
        )
    finally:
        provision._end_install("gate-pending")
    assert calls == []


def test_lock_conflict_messages_are_recognized():
    assert provision.lock_conflict(
        "System management is locked by the application with pid 30363 (zypper)."
    )
    assert provision.lock_conflict(
        "E: Could not get lock /var/lib/apt/lists/lock. It is held by process 1 (apt-get)"
    )
    assert provision.lock_conflict(
        "error: failed to synchronize all databases (unable to lock database)"
    )
    assert provision.lock_conflict("desktop ready") is None


def test_ubuntu_repo_is_ensured_for_an_edited_script(monkeypatch):
    import asyncio

    from services import session_service

    ensured: list[dict] = []
    monkeypatch.setattr(
        provision, "_ensure_mozilla_repo", lambda caps: ensured.append(caps) or True
    )
    monkeypatch.setattr(
        session_service,
        "command_capture",
        lambda *_args, **_kwargs: {
            "ok": True,
            "timed_out": False,
            "returncode": 0,
            "output": "ready",
        },
    )

    asyncio.run(
        provision.install(
            "ubuntu-gate",
            _caps("ubuntu", "debian", "apt-get"),
            "xfce",
            edited_script="apt-get install -y firefox\n",
        )
    )
    assert len(ensured) == 1


def test_ubuntu_repo_failure_stops_a_firefox_install(monkeypatch):
    import asyncio

    import pytest

    monkeypatch.setattr(provision, "_ensure_mozilla_repo", lambda _caps: False)

    with pytest.raises(ValueError, match="Mozilla's apt repository"):
        asyncio.run(
            provision.install(
                "ubuntu-offline",
                _caps("ubuntu", "debian", "apt-get"),
                "xfce",
                edited_script="apt-get install -y firefox\n",
            )
        )


def test_install_clears_the_gate_when_the_capture_raises(monkeypatch):
    import asyncio

    from services import session_service

    def boom(*_args, **_kwargs):
        raise RuntimeError("capture failed")

    monkeypatch.setattr(session_service, "command_capture", boom)

    with pytest.raises(RuntimeError, match="capture failed"):
        asyncio.run(
            provision.install("gate-exception", _caps("debian"), "xfce", edited_script="true")
        )
    assert "gate-exception" not in provision._INSTALLING

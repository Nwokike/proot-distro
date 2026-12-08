"""Minimal desktop provisioning uses verified package-manager names."""

from __future__ import annotations

from services.desk_service import provision


def _caps(distro: str, like: str = "") -> dict:
    return {"os": {"distro_id": distro, "distro_like": like}}


def test_debian_xfce_script_is_minimal_and_has_no_guest_x_server():
    script = provision.install_script(_caps("debian"), "xfce")

    assert "apt-get install" in script
    assert "xfce4-session" in script and "xfwm4" in script and "xfce4-panel" in script
    assert "dbus-x11" in script
    assert "gdk-pixbuf-query-loaders" in script and "fc-cache -f" in script
    assert "Xvfb" not in script and "xauth" not in script
    assert "1280x1024" not in script


def test_fedora_uses_dbus_tools_not_dbus_x11():
    script = provision.install_script(_caps("fedora"), "xfce")

    assert "dbus-daemon" in script and "dbus-tools" in script
    assert "dbus-x11" not in script
    assert "xfce4-settings" in script


def test_supported_desktops_follow_the_package_manager():
    assert provision.supported_desktops(_caps("debian")) == ("xfce", "lxqt", "mate", "kde")
    assert "kde" not in provision.supported_desktops(_caps("alpine"))
    assert provision.package_manager_for(_caps("ubuntu", "debian")) == "apt-get"
    assert provision.unsupported_reason(_caps("unknown")) is not None


def test_probe_error_is_reported_as_a_probe_error():
    reason = provision.unsupported_reason({"error": "rootfs disappeared"})
    assert reason == "Could not inspect this container: rootfs disappeared"


def test_void_uses_xbps():
    script = provision.install_script(_caps("void"), "xfce")

    assert "xbps-install" in script
    assert "xfce4-session" in script

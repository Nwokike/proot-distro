"""The native X11 display runtime (Xlorie + PulseAudio).

Pure tests: the guest env/script, the shared-tmp mapping, the session model and
the PulseAudio config. Android-only code (jnius/app_process) is covered by the
extension's own tests; here we assert the app-side contract the manager relies
on.
"""

from __future__ import annotations

import pytest

from services.desk_service import display_env, pulse, script, x11_paths
from services.desk_service.models import DeskSession, DeskStatus, session_key, write_guest_script


def test_guest_display_env_uses_a_unix_socket_and_no_xauth() -> None:
    env = display_env.guest_display_env(3)
    assert env["DISPLAY"] == ":3"
    assert "XAUTHORITY" not in env
    assert env["PULSE_SERVER"] == "127.0.0.1:4713"
    assert env["DBUS_SESSION_BUS_ADDRESS"].startswith("unix:path=/tmp/x11/bus-3")


def test_bare_display_omits_the_session_bus() -> None:
    env = display_env.guest_display_env(0, bus=False)
    assert "DBUS_SESSION_BUS_ADDRESS" not in env


def test_guest_script_waits_for_the_socket_and_has_no_xauth_or_tunnel() -> None:
    text = script.build_guest_script(
        display=2, pulse=True, notifications=True, app_command="startxfce4"
    )
    assert "export DISPLAY=:2" in text
    assert "export PULSE_SERVER=127.0.0.1:4713" in text
    assert ".X11-unix/X2" in text
    assert "XAUTHORITY" not in text
    assert "localhost.run" not in text
    assert "ssh " not in text
    assert "dbus-monitor" in text
    assert "startxfce4" in text


def test_guest_script_omits_pulse_when_the_daemon_is_dead() -> None:
    text = script.build_guest_script(display=0, pulse=False, app_command="xterm")
    assert "PULSE_SERVER" not in text


def test_guest_script_validates_its_inputs() -> None:
    with pytest.raises(ValueError):
        script.build_guest_script(display=100, app_command="xterm")
    with pytest.raises(ValueError):
        script.build_guest_script(display=0, app_command="   ")


def test_write_guest_script_uses_the_shared_tmp_dir(monkeypatch, tmp_path) -> None:
    shared = tmp_path / "shared-tmp"
    rootfs = tmp_path / "rootfs"
    monkeypatch.setattr(
        x11_paths.storage_paths,
        "data_root",
        lambda: tmp_path,
    )
    monkeypatch.setattr(
        x11_paths.storage_paths,
        "containers_dir",
        lambda: rootfs,
    )
    path = write_guest_script("demo", "echo hi\n", 1, shared_tmp=True)
    assert path == "/tmp/x11/run-display-1.sh"  # noqa: S108 - guest path
    assert (shared / "x11" / "run-display-1.sh").read_text(encoding="utf-8") == "echo hi\n"
    path = write_guest_script("demo", "echo hi\n", 2, shared_tmp=False)
    assert (rootfs / "demo" / "rootfs" / "tmp" / "x11" / "run-display-2.sh").is_file()
    assert path == "/tmp/x11/run-display-2.sh"  # noqa: S108 - guest path


def test_session_key_and_defaults() -> None:
    assert session_key("ubuntu", 4) == "ubuntu:4"
    session = DeskSession(container="ubuntu", key="ubuntu:0", display=0, tag="ubuntu-0")
    assert session.status is DeskStatus.IDLE
    assert session.mic is False
    assert session.mode == "app"
    assert session.login_options == {}
    assert session.log_tail.maxlen == 300


def test_pulse_config_maps_every_module_option(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(
        pulse,
        "module_path",
        lambda name: tmp_path / name,
    )
    path = pulse.write_pulse_config(
        tmp_path,
        mic=True,
        latency_ms=40,
        pm=2,
        rate=48000,
        no_close_hack=True,
        mic_rate=16000,
        mic_format="s16le",
        mic_channels=1,
    )
    text = path.read_text(encoding="utf-8")
    assert "module-aaudio-sink.so" in text
    assert "latency=40" in text
    assert "pm=2" in text
    assert "rate=48000" in text
    assert "no_close_hack=1" in text
    assert "module-sles-source.so" in text
    assert "rate=16000" in text
    assert "format=s16le" in text
    assert "channels=1" in text
    assert "module-native-protocol-tcp.so" in text
    assert "port=4713" in text


def test_guest_tmp_dir_shared_vs_rootfs(monkeypatch, tmp_path) -> None:
    rootfs = tmp_path / "containers"
    monkeypatch.setattr(
        x11_paths.storage_paths,
        "data_root",
        lambda: tmp_path,
    )
    monkeypatch.setattr(
        x11_paths.storage_paths,
        "containers_dir",
        lambda: rootfs,
    )
    shared = x11_paths.guest_tmp_dir("demo", shared_tmp=True)
    assert shared == tmp_path / "shared-tmp"
    own = x11_paths.guest_tmp_dir("demo", shared_tmp=False)
    assert own == rootfs / "demo" / "rootfs" / "tmp"
    assert shared.is_dir() and own.is_dir()

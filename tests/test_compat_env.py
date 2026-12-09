"""The proot compatibility environment (Electron/Firefox sandboxes)."""

from __future__ import annotations

from services import compat_env
from services.desk_service.display_env import guest_display_env


def test_electron_and_firefox_switches_are_global():
    env = compat_env.PROOT_COMPAT_ENV
    assert env["ELECTRON_DISABLE_SANDBOX"] == "1"
    assert env["MOZ_DISABLE_CONTENT_SANDBOX"] == "1"
    assert env["MOZ_DISABLE_RDD_SANDBOX"] == "1"
    assert "--no-sandbox" in env["CHROMIUM_FLAGS"]


def test_display_env_carries_compat():
    env = guest_display_env(0)
    assert env["DISPLAY"] == ":0"
    assert env["ELECTRON_DISABLE_SANDBOX"] == "1"


def test_profile_script_is_idempotent(tmp_path):
    path = compat_env.ensure_profile_script(tmp_path)
    assert path is not None
    text = path.read_text(encoding="utf-8")
    assert "ELECTRON_DISABLE_SANDBOX=1" in text
    compat_env.ensure_profile_script(tmp_path)
    assert path.read_text(encoding="utf-8") == text

"""Shortcut payloads survive the deep-link/intent boundary."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from services import shortcut_service

ROOT = Path(__file__).resolve().parents[1]


def test_shortcut_api_uses_framework_classes_only():
    """AndroidX shortcut classes are R8-stripped from the release APK."""
    source = (ROOT / "src" / "services" / "shortcut_service.py").read_text(encoding="utf-8")
    assert "androidx." not in source
    assert "Context.SHORTCUT_SERVICE" in source
    assert "android.content.pm.ShortcutInfo$Builder" in source


def test_shortcut_payload_travels_in_the_data_uri():
    """ShortcutInfo rejects non-persistable Bundle extras; use the URI instead."""
    source = (ROOT / "src" / "services" / "shortcut_service.py").read_text(encoding="utf-8")
    assert "intent.putExtra" not in source
    assert "intent.setData(Uri.parse(_payload_uri(payload)))" in source
    assert "Builder(activity)" in source and ".setId(str(shortcut_id))" in source


def test_shortcut_icon_is_optional_and_failures_have_reasons():
    source = (ROOT / "src" / "services" / "shortcut_service.py").read_text(encoding="utf-8")
    assert "builder = builder.setIcon(icon)" in source
    assert "shortcut icon: app icon" in source
    assert 'return "error: shortcuts need Android 8.0 or newer"' in source
    assert 'return "error: Android\'s shortcut manager is unavailable"' in source
    assert 'return "error: the shortcut signing key is unavailable"' in source


def test_launch_payload_is_consumed_once(monkeypatch):
    payload = {"container": "debian", "command": "zcode", "options": {}}
    signed = shortcut_service.signed_payload(payload)
    assert signed is not None

    class FakeIntent:
        def __init__(self, data):
            self.data = data

        def getDataString(self):
            return self.data

        def setData(self, value):
            self.data = value

        def getStringExtra(self, _key):
            return None

        def removeExtra(self, _key):
            return None

    class FakeActivity:
        def __init__(self, intent):
            self.intent = intent

        def getIntent(self):
            return self.intent

        def setIntent(self, intent):
            self.intent = intent

    intent = FakeIntent(shortcut_service._payload_uri(signed))
    activity = FakeActivity(intent)
    monkeypatch.setattr(shortcut_service, "_activity", lambda: activity)

    assert shortcut_service.launch_payload() == payload
    assert intent.data is None
    assert shortcut_service.launch_payload() is None


def test_payload_uri_round_trip():
    payload = {"container": "kali-rolling", "command": "zcode", "options": {"work_dir": "/root"}}
    signed = shortcut_service.signed_payload(payload)
    assert signed is not None
    uri = shortcut_service._payload_uri(signed)

    assert shortcut_service.payload_from_uri(uri) == payload


def test_unsigned_or_tampered_payloads_are_rejected():
    payload = {"container": "debian", "command": "rm -rf /root", "options": {}}
    legacy = shortcut_service._payload_uri(json.dumps(payload, separators=(",", ":")))
    assert shortcut_service.payload_from_uri(legacy) is None

    signed = json.loads(shortcut_service.signed_payload(payload) or "{}")
    signed["payload"]["command"] = "touch /root/pwned"
    forged = shortcut_service._payload_uri(json.dumps(signed, separators=(",", ":")))
    assert shortcut_service.payload_from_uri(forged) is None


def test_other_routes_are_ignored():
    assert shortcut_service.payload_from_uri("https://example.com") is None
    assert shortcut_service.payload_from_uri("prootdistro://other?payload={}") is None


def test_long_press_actions_name_the_action_and_container():
    """No duplicate New terminal/Open pair: each container gets a Terminal and
    (when installed) a Desktop action, with their own drawables."""
    source = (ROOT / "src" / "app_controller.py").read_text(encoding="utf-8")
    service = (ROOT / "src" / "services" / "shortcut_service.py").read_text(encoding="utf-8")
    assert 'f"Terminal {name}"' in source
    assert 'f"Desktop {name}"' in source
    assert "ic_shortcut_terminal" in source and "ic_shortcut_desktop" in source
    assert '"kind": "shell"' in source and '"kind": "open"' in source
    assert '"desktop": True' in source
    assert '"pd:new-terminal"' not in source and '"pd:open:' not in source
    # Per-action drawable lookup, resolved by name from the packaged resources.
    assert "getIdentifier" in service and 'action.get("icon")' in service


def test_close_app_screen_removes_the_apps_task(monkeypatch):
    class FakeActivity:
        def __init__(self):
            self.calls = []

        def finishAndRemoveTask(self):
            self.calls.append("finishAndRemoveTask")

    activity = FakeActivity()
    monkeypatch.setattr(shortcut_service, "_activity", lambda: activity)
    assert shortcut_service.close_app_screen() is True
    assert activity.calls == ["finishAndRemoveTask"]

    def _no_activity():
        raise RuntimeError("no activity")

    monkeypatch.setattr(shortcut_service, "_activity", _no_activity)
    assert shortcut_service.close_app_screen() is False


def test_shortcut_display_launch_closes_the_app_screen_only_after_the_window(monkeypatch):
    from types import SimpleNamespace

    from app_controller import AppController
    from controller_actions import display_launch

    ctl = object.__new__(AppController)
    closed = []
    running = []
    monkeypatch.setattr(shortcut_service, "close_app_screen", lambda: closed.append(True) or True)
    monkeypatch.setattr(display_launch, "_CLOSE_APP_DELAY_SEC", 0)
    ctl.desk_manager = SimpleNamespace(running=lambda: list(running))

    # Not a shortcut launch: the app stays.
    ctl._close_after_display = False
    asyncio.run(ctl._close_app_if_requested())
    assert closed == []

    # A shortcut launch whose display died during the delay: the app stays to show why.
    ctl._close_after_display = True
    asyncio.run(ctl._close_app_if_requested())
    assert closed == [] and ctl._close_after_display is False

    # A shortcut launch with a running display: the app screen goes, once.
    running.append(object())
    ctl._close_after_display = True
    asyncio.run(ctl._close_app_if_requested())
    assert closed == [True] and ctl._close_after_display is False
    asyncio.run(ctl._close_app_if_requested())
    assert closed == [True]

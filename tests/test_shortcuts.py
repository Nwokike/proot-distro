"""Shortcut payloads survive the deep-link/intent boundary."""

from __future__ import annotations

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


def test_payload_uri_round_trip():
    payload = {"container": "kali-rolling", "command": "zcode", "options": {"work_dir": "/root"}}
    uri = shortcut_service._payload_uri(json.dumps(payload, separators=(",", ":")))

    assert shortcut_service.payload_from_uri(uri) == payload


def test_other_routes_are_ignored():
    assert shortcut_service.payload_from_uri("https://example.com") is None
    assert shortcut_service.payload_from_uri("prootdistro://other?payload={}") is None

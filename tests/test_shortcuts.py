"""Shortcut payloads survive the deep-link/intent boundary."""

from __future__ import annotations

import json

from services import shortcut_service


def test_payload_uri_round_trip():
    payload = {"container": "kali-rolling", "command": "zcode", "options": {"work_dir": "/root"}}
    uri = shortcut_service._payload_uri(json.dumps(payload, separators=(",", ":")))

    assert shortcut_service.payload_from_uri(uri) == payload


def test_other_routes_are_ignored():
    assert shortcut_service.payload_from_uri("https://example.com") is None
    assert shortcut_service.payload_from_uri("prootdistro://other?payload={}") is None

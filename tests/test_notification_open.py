"""Notification tap/Open must reach the native display, not just Flet state."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from controller_actions.app_misc import AppMiscMixin
from controller_actions.session_fgs import SessionFgsMixin
from core.state import state
from services.desk_service import x11_runtime


class _Manager:
    def __init__(self, sessions: list[SimpleNamespace]) -> None:
        self._sessions = sessions

    def get(self, key: str):
        return next((s for s in self._sessions if s.key == key), None)

    def running(self):
        return self._sessions


class _Controller(AppMiscMixin):
    def __init__(self, sessions: list[SimpleNamespace]) -> None:
        self.desk_manager = _Manager(sessions)
        self.session_manager = SimpleNamespace(entries={})


@pytest.fixture(autouse=True)
def _clean_state():
    state.active_display = None
    state.active_session = None


def test_tap_payload_opens_the_native_activity(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(x11_runtime, "start_activity", calls.append)
    session = SimpleNamespace(key="debian:0", tag="debian-0")
    controller = _Controller([session])

    controller._on_notification_tap(SimpleNamespace(payload="display:debian:0"))

    assert calls == ["debian-0"]
    assert state.active_display == "debian:0"


def test_payload_still_opens_after_the_manager_forgot_the_session(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(x11_runtime, "start_activity", calls.append)
    controller = _Controller([])

    controller._on_notification_tap(SimpleNamespace(payload="display:kali:2"))

    assert calls == ["kali-2"]


def test_payload_display_wins_over_another_running_display(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(x11_runtime, "start_activity", calls.append)
    other = SimpleNamespace(key="debian:1", tag="debian-1")
    controller = _Controller([other])

    controller._on_notification_tap(SimpleNamespace(payload="display:kali:2"))

    assert calls == ["kali-2"]


def test_shell_payload_selects_the_shell_not_a_display(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(x11_runtime, "start_activity", calls.append)
    controller = _Controller([])
    controller.session_manager.entries = {"debian:1": object()}

    controller._on_notification_tap(SimpleNamespace(payload="shell:debian:1"))

    assert calls == []
    assert state.active_session == "debian:1"


def test_missing_payload_falls_back_to_a_running_display(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(x11_runtime, "start_activity", calls.append)
    session = SimpleNamespace(key="arch:1", tag="arch-1")
    controller = _Controller([session])

    controller._on_notification_tap(SimpleNamespace(payload=None))

    assert calls == ["arch-1"]
    assert state.active_display == "arch:1"


def test_fgs_target_includes_a_starting_display():
    """The first notification carries the real mic/payload instead of being
    re-posted with different state when the session flips to RUNNING."""
    session = SimpleNamespace(key="kali-rolling:0")

    class _StartManager:
        def starting(self):
            return [session]

        def running(self):
            return []

    class _FgsController(SessionFgsMixin):
        desk_manager = _StartManager()

    assert _FgsController()._mic_target() is session

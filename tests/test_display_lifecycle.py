"""Display lifecycle regressions: cancelled starts and clean teardown."""

from __future__ import annotations

import asyncio
import threading
from types import SimpleNamespace

from controller_actions.display_session import DisplaySessionMixin
from core.state import state
from services.desk_service import DeskStatus, x11_runtime
from services.desk_service.models import DeskSession
from services.desk_service.process_mixin import ProcessMixin


class _Ads:
    async def show_interstitial(self) -> None:
        return None


class _Manager:
    def __init__(self, session) -> None:
        self.session = session

    async def start(self, *_args, **_kwargs):
        return self.session

    def running(self):
        return []

    def for_container(self, _container):
        return []


class _Ctl(DisplaySessionMixin):
    def __init__(self, session) -> None:
        self.desk_manager = _Manager(session)
        self.ad_service = _Ads()
        self.preferences: list[dict] = []
        self.snacks: list[str] = []

    def _display_settings(self) -> dict:
        return {"mic": False, "forward_guest_notifications": False}

    async def _ensure_mic_permission(self) -> bool:
        return False

    async def _update_fgs(self, force: bool = False) -> None:
        return None

    def show_snack(self, message: str) -> None:
        self.snacks.append(message)


def test_a_cancelled_start_is_not_reported_as_running():
    state.active_display = None
    state.display_status = "idle"
    session = SimpleNamespace(key="debian:0", display=0, status=DeskStatus.IDLE, error="")
    ctl = _Ctl(session)

    asyncio.run(ctl.start_display("debian", "xterm"))

    assert state.active_display is None
    assert state.display_status == "idle"


def test_clean_teardown_always_stops_the_native_activity(monkeypatch):
    calls: list[str] = []
    monkeypatch.setattr(x11_runtime, "clean_x11_files", lambda *_a: None)
    monkeypatch.setattr(x11_runtime, "consume_closed_marker", lambda *_a: None)
    monkeypatch.setattr(x11_runtime, "stop_activity", calls.append)

    session = DeskSession(container="debian", key="debian:0", display=0, tag="debian-0")
    session.status = DeskStatus.RUNNING
    session._server_process = None
    session._process = None

    class _P(ProcessMixin):
        def __init__(self) -> None:
            self._lock = threading.RLock()

    _P()._stop_sync(session)

    assert calls == ["debian-0"]
    assert session.status is DeskStatus.IDLE


def test_a_failed_mic_reconfigure_restores_the_previous_state():
    from services.desk_service.manager import DeskManager

    manager = DeskManager()
    session = DeskSession(container="debian", key="debian:0", display=0, tag="debian-0")
    session.status = DeskStatus.RUNNING
    session.mic = False
    manager._sessions[session.key] = session
    calls: list[bool] = []

    def _ensure(**kwargs) -> bool:
        calls.append(bool(kwargs.get("mic")))
        return False

    manager._ensure_pulseaudio = _ensure

    result = asyncio.run(manager.set_mic(session.key, True))

    assert result is False
    assert session.mic is False
    assert calls == [True, False]

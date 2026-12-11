"""Lifecycle wakelock: forward to the shared service, no-op before it mounts."""

from __future__ import annotations

from controller_actions.app_misc import AppMiscMixin


class _Wakelock:
    def __init__(self) -> None:
        self.calls: list[str] = []

    async def enable(self) -> None:
        self.calls.append("enable")

    async def disable(self) -> None:
        self.calls.append("disable")


class _Page:
    def __init__(self, wakelock) -> None:
        self.wakelock = wakelock
        self.tasks: list[object] = []

    def run_task(self, fn) -> None:
        self.tasks.append(fn)


class _Controller(AppMiscMixin):
    def __init__(self, page) -> None:
        self.page = page


def test_wakelock_forwards_to_the_shared_service() -> None:
    service = _Wakelock()
    page = _Page(service)
    controller = _Controller(page)
    controller._wakelock(True)
    controller._wakelock(False)
    assert page.tasks == [service.enable, service.disable]


def test_wakelock_is_a_noop_before_the_service_is_mounted() -> None:
    page = _Page(None)
    controller = _Controller(page)
    controller._wakelock(True)  # must not raise
    assert page.tasks == []


async def test_startup_update_failure_is_silent(monkeypatch) -> None:
    from services import update_service

    async def _fail():
        raise RuntimeError("offline")

    monkeypatch.setattr(update_service, "check_for_update", _fail)

    class _C(AppMiscMixin):
        prefs = None

    await _C()._check_for_updates()  # must not raise a page error


async def test_update_check_runs_on_every_call(monkeypatch) -> None:
    """No 6-hour throttle: start, resume and reconnect each check the feed."""
    from services import update_service

    calls: list[int] = []

    async def _check():
        calls.append(1)
        return update_service.UpdateCheck(update_service.UpdateStatus.UP_TO_DATE, None)

    monkeypatch.setattr(update_service, "check_for_update", _check)

    class _C(AppMiscMixin):
        prefs = None

    controller = _C()
    await controller._check_for_updates()
    await controller._check_for_updates()
    assert len(calls) == 2

"""Reset safety and install-job retry ordering."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

from controller_actions.distro_actions import DistroActions
from controller_actions.job_actions import JobActionsMixin


class _Outcome:
    def __init__(self, ok: bool, detail: str = "") -> None:
        self.ok = ok
        self.detail = detail
        self.output = ""


class _Proot:
    def __init__(self, *, install_ok: bool = True, install_raises: bool = False) -> None:
        self.calls: list[tuple] = []
        self.install_ok = install_ok
        self.install_raises = install_raises

    def rename_container(self, orig: str, new: str):
        self.calls.append(("rename", orig, new))
        return _Outcome(True)

    def install(self, image: str, name: str, **kwargs):
        self.calls.append(("install", image, name, kwargs))
        if self.install_raises:
            raise RuntimeError("registry down")
        return _Outcome(self.install_ok)

    def remove_container(self, name: str):
        self.calls.append(("remove", name))
        return _Outcome(True)

    @staticmethod
    def friendly_job_error(_outcome) -> str:
        return "error"


class _ResetCtl(DistroActions):
    def __init__(self, proot: _Proot) -> None:
        self.proot = proot
        self.remembered: list[tuple] = []
        self.snacks: list[str] = []

    def _remember_install(self, name, image, arch, insecure) -> None:
        self.remembered.append((name, image, arch, insecure))

    def show_snack(self, message: str) -> None:
        self.snacks.append(message)


def test_insecure_reset_backs_up_then_drops_the_old_container():
    proot = _Proot(install_ok=True)
    ctl = _ResetCtl(proot)

    outcome = asyncio.run(ctl._reset_insecure("debian", {"image": "reg/debian", "arch": "aarch64"}))

    assert outcome.ok is True
    assert proot.calls[0][0] == "rename" and proot.calls[0][1] == "debian"
    backup = proot.calls[0][2]
    assert backup.startswith("debian-reset-")
    assert proot.calls[1] == (
        "install",
        "reg/debian",
        "debian",
        {"override_arch": "aarch64", "allow_insecure": True},
    )
    assert proot.calls[2] == ("remove", backup)
    assert ctl.remembered == [("debian", "reg/debian", "aarch64", True)]


def test_insecure_reset_restores_the_original_when_install_fails():
    proot = _Proot(install_ok=False)
    ctl = _ResetCtl(proot)

    outcome = asyncio.run(ctl._reset_insecure("debian", {"image": "reg/debian"}))

    assert outcome.ok is False
    backup = proot.calls[0][2]
    assert ("remove", "debian") in proot.calls
    assert ("rename", backup, "debian") in proot.calls
    assert ctl.remembered == []


def test_insecure_reset_restores_the_original_when_install_raises():
    proot = _Proot(install_raises=True)
    ctl = _ResetCtl(proot)

    outcome = asyncio.run(ctl._reset_insecure("debian", {"image": "reg/debian"}))

    assert outcome.ok is False
    backup = proot.calls[0][2]
    assert ("remove", "debian") in proot.calls
    assert ("rename", backup, "debian") in proot.calls


class _Store:
    def __init__(self, job) -> None:
        self.job = job
        self.dismissed: list[str] = []

    def get(self, _job_id):
        return self.job

    def dismiss(self, job_id: str) -> None:
        self.dismissed.append(job_id)


class _RetryCtl(JobActionsMixin):
    def __init__(self, store: _Store) -> None:
        self.install_jobs = store
        self.calls: list[dict] = []
        self.dismissed_at_call: list[int] = []

    async def install_desktop(self, container, desktop_env, edited_script, replace_job_id=None):
        self.calls.append(
            {
                "container": container,
                "desktop_env": desktop_env,
                "edited_script": edited_script,
                "replace_job_id": replace_job_id,
            }
        )
        self.dismissed_at_call.append(len(self.install_jobs.dismissed))


def test_retry_hands_the_old_id_to_the_new_install_instead_of_deleting_it_first():
    job = SimpleNamespace(
        id="job-old",
        active=False,
        kind="desktop",
        target="debian",
        metadata={"container": "debian", "desktop_env": "xfce", "edited_script": "true"},
    )
    store = _Store(job)
    ctl = _RetryCtl(store)

    asyncio.run(ctl.retry_job("job-old"))

    assert ctl.calls == [
        {
            "container": "debian",
            "desktop_env": "xfce",
            "edited_script": "true",
            "replace_job_id": "job-old",
        }
    ]
    # install_desktop owns the dismissal, and only after the new job exists.
    assert ctl.dismissed_at_call == [0]

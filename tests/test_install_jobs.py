"""Install-job store and background-install wiring contracts."""

from __future__ import annotations

import json
from pathlib import Path

from services import install_jobs

ROOT = Path(__file__).resolve().parents[1]


def _store() -> install_jobs.InstallJobStore:
    return install_jobs.InstallJobStore()


def test_job_writes_log_and_snapshot():
    store = _store()
    job = store.start(kind="desktop", target="debian", title="XFCE in debian")
    store.feed(job, b"step 1\nstep 2\n")
    snap = store.snapshot()[0]
    assert snap["id"] == job.id
    assert snap["status"] == "running"
    assert "log" not in snap  # Home reads summaries; the dialog reads job.tail
    assert "step 2" in "\n".join(job.tail)
    assert Path(job.log_path).read_text(encoding="utf-8").endswith("step 2\n")


def test_finished_job_survives_reload():
    store = _store()
    job = store.start(kind="desktop", target="debian", title="XFCE in debian")
    store.finish(job, install_jobs.JobStatus.SUCCESS, stage="XFCE is installed.")

    reopened = _store()
    assert reopened.load_interrupted() == 1
    loaded = reopened.get(job.id)
    assert loaded is not None
    assert loaded.status is install_jobs.JobStatus.SUCCESS
    assert loaded.stage == "XFCE is installed."


def test_running_job_becomes_interrupted_and_is_persisted():
    store = _store()
    job = store.start(kind="desktop", target="debian", title="XFCE in debian")
    store.feed(job, b"downloading\n")

    reopened = _store()
    reopened.load_interrupted()
    loaded = reopened.get(job.id)
    assert loaded is not None
    assert loaded.status is install_jobs.JobStatus.INTERRUPTED
    assert "interrupted" in loaded.stage
    record = json.loads((store._dir() / f"{job.id}.json").read_text(encoding="utf-8"))
    assert record["status"] == "interrupted"


def test_cancel_invokes_the_session_stop_once():
    store = _store()
    job = store.start(kind="desktop", target="debian", title="XFCE in debian")
    calls: list[bool] = []
    job.cancel = lambda: calls.append(True)

    assert store.cancel(job.id) is True
    assert store.cancel(job.id) is True  # still active until the run reports
    assert calls == [True, True]
    assert job.metadata["cancelled"] is True
    assert job.stage == "stopping…"


def test_dismiss_removes_record_and_log():
    store = _store()
    job = store.start(kind="desktop", target="debian", title="XFCE in debian")
    log = Path(job.log_path)
    store.dismiss(job.id)  # active jobs cannot lose their record/log
    assert store.get(job.id) is not None and log.is_file()
    store.finish(job, install_jobs.JobStatus.FAILED, stage="failed")
    assert log.is_file()

    store.dismiss(job.id)
    assert store.get(job.id) is None
    assert not (store._dir() / f"{job.id}.json").exists()
    assert not log.exists()


def test_background_install_is_wired_into_home_fgs_wakelock_and_shutdown():
    home = (ROOT / "src" / "screens" / "distro" / "__init__.py").read_text(encoding="utf-8")
    fgs = (ROOT / "src" / "controller_actions" / "session_fgs.py").read_text(encoding="utf-8")
    misc = (ROOT / "src" / "controller_actions" / "app_misc.py").read_text(encoding="utf-8")
    shutdown = (ROOT / "src" / "controller_actions" / "session_open.py").read_text(encoding="utf-8")

    assert "build_jobs_section(page, methods, st)" in home
    assert "store.active()" in fgs and "Installing" in fgs
    assert "store.active()" in misc
    assert "store.cancel(job.id)" in shutdown


def test_files_modal_is_bounded_and_the_search_does_not_expand():
    source = (ROOT / "src" / "screens" / "files" / "modal.py").read_text(encoding="utf-8")
    assert "expand=False" in source
    assert "layout.dialog_width" in source
    assert "layout.sheet_size" in source
    assert "CLOSE_ROUNDED" in source  # the title X, always inside the dialog

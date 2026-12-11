"""Persistent install jobs: one record per desktop install (and future jobs)."""

from __future__ import annotations

import json
import logging
import re
import threading
import time
import uuid
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from core import storage_paths

logger = logging.getLogger(__name__)

MAX_TAIL = 400
MAX_JOBS = 30
LOG_TAIL_BYTES = 16 * 1024
# A verbose apt/dnf install can print tens of MB. Bound each durable job log
# (the in-memory tail above stays the UI's live view).
LOG_MAX_BYTES = 4 * 1024 * 1024
_ANSI = re.compile(r"\x1b\[[0-9;]*m")


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"
    INTERRUPTED = "interrupted"


@dataclass
class InstallJob:
    id: str
    kind: str
    target: str
    title: str
    status: JobStatus = JobStatus.QUEUED
    stage: str = ""
    started_at: float = field(default_factory=time.time)
    ended_at: float | None = None
    returncode: int | None = None
    log_path: str = ""
    tail: deque[str] = field(default_factory=lambda: deque(maxlen=MAX_TAIL))
    cancel: Callable | None = None
    metadata: dict = field(default_factory=dict)

    @property
    def active(self) -> bool:
        return self.status in (JobStatus.QUEUED, JobStatus.RUNNING)

    def snapshot(self) -> dict:
        return {
            "id": self.id,
            "kind": self.kind,
            "target": self.target,
            "title": self.title,
            "status": self.status.value,
            "stage": self.stage,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "returncode": self.returncode,
        }

    def _record(self) -> dict:
        return {
            "id": self.id,
            "kind": self.kind,
            "target": self.target,
            "title": self.title,
            "status": self.status.value,
            "stage": self.stage,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "returncode": self.returncode,
            "log_path": self.log_path,
            "metadata": self.metadata,
        }


class InstallJobStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._jobs: dict[str, InstallJob] = {}
        self.on_change: Callable | None = None
        self._last_feed_notify = 0.0

    def _dir(self) -> Path:
        return storage_paths.data_root() / "install-jobs"

    def _notify(self) -> None:
        callback = self.on_change
        if callback is None:
            return
        try:
            callback()
        except Exception:
            logger.debug("install-jobs callback failed", exc_info=True)

    def _persist(self, job: InstallJob) -> None:
        try:
            folder = self._dir()
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"{job.id}.json").write_text(
                json.dumps(job._record(), indent=0), encoding="utf-8"
            )
        except OSError as exc:
            logger.debug("install job persist failed: %r", exc)

    def start(
        self,
        *,
        kind: str,
        target: str,
        title: str,
        metadata: dict | None = None,
    ) -> InstallJob:
        safe = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in target)[:40]
        job = InstallJob(
            id=f"{kind}-{safe}-{uuid.uuid4().hex[:8]}",
            kind=kind,
            target=target,
            title=title,
            status=JobStatus.RUNNING,
            stage="starting…",
            metadata=dict(metadata or {}),
        )
        try:
            folder = self._dir()
            folder.mkdir(parents=True, exist_ok=True)
            job.log_path = str(folder / f"{job.id}.log")
            Path(job.log_path).write_text(f"# {title}\n", encoding="utf-8")
        except OSError as exc:
            logger.debug("install job log unavailable: %r", exc)
        with self._lock:
            self._jobs[job.id] = job
        self._persist(job)
        self._notify()
        self._prune()
        return job

    def feed(self, job: InstallJob, data: bytes) -> None:
        text = data.decode("utf-8", "replace")
        lines = text.replace("\r", "").splitlines()
        with self._lock:
            for line in lines:
                clean = _ANSI.sub("", line).strip()
                if clean:
                    job.tail.append(clean)
            if job.log_path:
                try:
                    with open(job.log_path, "ab") as handle:
                        if handle.tell() < LOG_MAX_BYTES:
                            handle.write(data)
                except OSError as exc:
                    logger.debug("install log write failed: %r", exc)
        if job.tail:
            job.stage = job.tail[-1][:200]
        # The live dialog reads job.tail directly; Home only needs a periodic
        # stage refresh, not one re-render per PTY chunk.
        now = time.monotonic()
        if now - self._last_feed_notify >= 1.0:
            self._last_feed_notify = now
            self._notify()

    def set_stage(self, job: InstallJob, stage: str) -> None:
        job.stage = stage[:200]
        self._persist(job)
        self._notify()

    def finish(
        self,
        job: InstallJob,
        status: JobStatus,
        *,
        stage: str = "",
        returncode: int | None = None,
    ) -> None:
        job.status = status
        job.ended_at = time.time()
        job.returncode = returncode
        if stage:
            job.stage = stage[:200]
        self._persist(job)
        self._notify()

    def finish_if_active(
        self,
        job: InstallJob,
        status: JobStatus,
        *,
        stage: str = "",
        returncode: int | None = None,
    ) -> bool:
        """Terminalize a job only if no other finisher got there first.

        The worker thread calls this so a job can never stay RUNNING when the
        page coroutine that normally calls finish() is cancelled or orphaned.
        """
        with self._lock:
            if not job.active:
                return False
            job.status = status
            job.ended_at = time.time()
            job.returncode = returncode
            if stage:
                job.stage = stage[:200]
        self._persist(job)
        self._notify()
        return True

    def cancel(self, job_id: str) -> bool:
        job = self.get(job_id)
        if job is None or not job.active:
            return False
        job.stage = "stopping…"
        job.metadata["cancelled"] = True
        callback = job.cancel
        if callback is not None:
            try:
                callback()
            except Exception as exc:
                logger.debug("install cancel callback failed: %r", exc)
        self._persist(job)
        self._notify()
        return True

    def dismiss(self, job_id: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job.active:
                return
            self._jobs.pop(job_id, None)
        if job is not None:
            try:
                (self._dir() / f"{job.id}.json").unlink(missing_ok=True)
                if job.log_path:
                    Path(job.log_path).unlink(missing_ok=True)
            except OSError:
                pass
        self._notify()

    def get(self, job_id: str) -> InstallJob | None:
        with self._lock:
            return self._jobs.get(job_id)

    def active(self) -> list[InstallJob]:
        with self._lock:
            return [job for job in self._jobs.values() if job.active]

    def snapshot(self) -> list[dict]:
        with self._lock:
            jobs = sorted(self._jobs.values(), key=lambda item: item.started_at, reverse=True)
        return [job.snapshot() for job in jobs[:MAX_JOBS]]

    def load_interrupted(self) -> int:
        folder = self._dir()
        if not folder.is_dir():
            return 0
        loaded = 0
        for path in sorted(folder.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
                job_id = str(record.get("id") or path.stem)
                with self._lock:
                    if job_id in self._jobs:
                        # A live/finished job in this process is authoritative;
                        # a warm re-init must not replace it with an interrupted
                        # copy from disk.
                        continue
                job = InstallJob(
                    id=job_id,
                    kind=str(record.get("kind") or "install"),
                    target=str(record.get("target") or ""),
                    title=str(record.get("title") or "Install"),
                    status=JobStatus(str(record.get("status") or "interrupted")),
                    stage=str(record.get("stage") or ""),
                    started_at=float(record.get("started_at") or time.time()),
                    ended_at=record.get("ended_at"),
                    returncode=record.get("returncode"),
                    log_path=str(record.get("log_path") or ""),
                    metadata=dict(record.get("metadata") or {}),
                )
                if job.status in (JobStatus.QUEUED, JobStatus.RUNNING):
                    job.status = JobStatus.INTERRUPTED
                    job.stage = "interrupted when the app closed; the log is preserved"
                    job.ended_at = time.time()
                    # Persist the repaired state: otherwise every later open
                    # re-reads "running" and appends another interrupted job.
                    self._persist(job)
                if job.log_path:
                    try:
                        with open(job.log_path, "rb") as handle:
                            handle.seek(0, 2)
                            size = handle.tell()
                            handle.seek(max(0, size - LOG_TAIL_BYTES))
                            for line in handle.read().decode("utf-8", "replace").splitlines():
                                if line.strip():
                                    job.tail.append(line)
                    except OSError:
                        pass
                with self._lock:
                    self._jobs[job.id] = job
                loaded += 1
            except (OSError, ValueError, TypeError) as exc:
                logger.debug("install job load skipped %s: %r", path, exc)
        self._prune()
        self._notify()
        return loaded

    def _prune(self) -> None:
        with self._lock:
            jobs = sorted(self._jobs.values(), key=lambda item: item.started_at, reverse=True)
            for job in jobs[MAX_JOBS:]:
                self._jobs.pop(job.id, None)
                try:
                    (self._dir() / f"{job.id}.json").unlink(missing_ok=True)
                    if job.log_path:
                        Path(job.log_path).unlink(missing_ok=True)
                except OSError:
                    pass


_SHARED: InstallJobStore | None = None


def shared_store() -> InstallJobStore:
    global _SHARED
    if _SHARED is None:
        _SHARED = InstallJobStore()
    return _SHARED

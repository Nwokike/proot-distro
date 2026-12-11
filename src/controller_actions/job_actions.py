"""Install-job actions: view, cancel, retry and dismiss."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class JobActionsMixin:
    async def cancel_job(self, job_id: str) -> None:
        if self.install_jobs.cancel(job_id):
            self.show_snack("stopping the install…")

    async def dismiss_job(self, job_id: str) -> None:
        self.install_jobs.dismiss(job_id)

    async def show_job(self, job_id: str) -> None:
        from components.install_jobs_ui import show_job_dialog

        show_job_dialog(self.page, self.install_jobs, job_id, self.methods)

    async def retry_job(self, job_id: str) -> None:
        job = self.install_jobs.get(job_id)
        if job is None or job.active:
            return
        meta = dict(job.metadata or {})
        container = str(meta.get("container") or job.target)
        desktop_env = str(meta.get("desktop_env") or "")
        if job.kind != "desktop" or not container or not desktop_env:
            return
        # install_desktop dismisses the old record only after the replacement
        # job exists, so an early return (busy, unknown desktop) keeps the
        # failure log.
        await self.install_desktop(
            container, desktop_env, meta.get("edited_script"), replace_job_id=job_id
        )

    async def open_job_desktop(self, job_id: str) -> None:
        job = self.install_jobs.get(job_id)
        if job is not None and job.kind == "desktop":
            await self.open_desktop(str(job.metadata.get("container") or job.target))

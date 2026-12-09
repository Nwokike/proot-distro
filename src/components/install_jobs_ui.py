"""Home install-job cards and the live job dialog."""

from __future__ import annotations

import asyncio

import flet as ft

from components import card, section_header
from core import theme, tokens

_STATUS_ICON = {
    "running": ft.Icons.SYNC_ROUNDED,
    "queued": ft.Icons.SCHEDULE_ROUNDED,
    "success": ft.Icons.CHECK_CIRCLE_ROUNDED,
    "failed": ft.Icons.ERROR_OUTLINE,
    "cancelled": ft.Icons.CANCEL_ROUNDED,
    "interrupted": ft.Icons.PAUSE_CIRCLE_OUTLINE,
}

_ACTIVE = ("running", "queued")


def _status_color(status: str) -> str:
    if status == "success":
        return theme.ok()
    if status in ("failed", "cancelled", "interrupted"):
        return theme.warn()
    return theme.primary()


def _job_row(job: dict, page: ft.Page, methods) -> ft.Control:
    status = str(job.get("status") or "")
    active = status in _ACTIVE
    title = str(job.get("title") or "Install")
    stage = str(job.get("stage") or status)
    actions: list[ft.Control] = []

    def _view(_e) -> None:
        page.run_task(methods.show_job, job["id"])

    if active:
        actions.append(ft.TextButton("View", on_click=_view))
        actions.append(
            ft.TextButton(
                "Stop",
                icon=ft.Icons.STOP_CIRCLE_OUTLINED,
                on_click=lambda _e: page.run_task(methods.cancel_job, job["id"]),
            )
        )
    else:
        if status == "success" and job.get("kind") == "desktop":
            actions.append(
                ft.FilledButton(
                    "Open",
                    height=tokens.CONTROL_SM,
                    style=ft.ButtonStyle(
                        shape=ft.RoundedRectangleBorder(radius=tokens.RADIUS_PILL)
                    ),
                    on_click=lambda _e: page.run_task(methods.open_job_desktop, job["id"]),
                )
            )
        if status in ("failed", "cancelled", "interrupted"):
            actions.append(
                ft.TextButton(
                    "Retry",
                    on_click=lambda _e: page.run_task(methods.retry_job, job["id"]),
                )
            )
        actions.append(ft.TextButton("View", on_click=_view))
        actions.append(
            ft.IconButton(
                icon=ft.Icons.CLOSE_ROUNDED,
                icon_size=tokens.ICON_SM,
                tooltip="Dismiss",
                on_click=lambda _e: page.run_task(methods.dismiss_job, job["id"]),
            )
        )

    leading = (
        ft.ProgressRing(
            width=tokens.PROGRESS_RING_SM,
            height=tokens.PROGRESS_RING_SM,
            stroke_width=tokens.PROGRESS_RING_STROKE,
        )
        if active
        else ft.Icon(
            _STATUS_ICON.get(status, ft.Icons.INFO_OUTLINE),
            size=tokens.ICON_MD,
            color=_status_color(status),
        )
    )
    return card(
        ft.Row(
            controls=[
                leading,
                ft.Column(
                    controls=[
                        ft.Text(
                            title,
                            size=tokens.FONT_SM,
                            weight=ft.FontWeight.W_600,
                            color=theme.text(),
                            max_lines=tokens.MAX_LINES_ONE,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Text(
                            stage,
                            size=tokens.FONT_XS,
                            color=theme.text_dim(),
                            max_lines=tokens.MAX_LINES_ONE,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                    spacing=tokens.SPACE_XXS,
                    expand=True,
                ),
                *actions,
            ],
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=tokens.SPACE_SM,
        ),
        padding=tokens.SPACE_SM,
    )


def build_jobs_section(page: ft.Page, methods, st) -> ft.Control | None:
    """Stacked install jobs for Home: active first, then recent finished."""
    _ = st.jobs_rev  # subscribe to job transitions
    jobs = list(st.jobs or [])
    if not jobs:
        return None
    jobs.sort(
        key=lambda item: (item.get("status") not in _ACTIVE, -float(item.get("started_at") or 0))
    )
    shown = jobs[:5]
    return ft.Column(
        controls=[
            section_header("Installs"),
            *[_job_row(job, page, methods) for job in shown],
        ],
        spacing=tokens.SPACE_XS,
    )


def show_job_dialog(page: ft.Page, store, job_id: str, methods) -> None:
    job = store.get(job_id)
    if job is None:
        return
    stage = ft.Text(
        job.stage or job.status.value,
        size=tokens.FONT_SM,
        color=theme.text(),
        expand=True,
    )
    log = ft.Text(
        "\n".join(job.tail)[-8000:] or "Starting…",
        font_family=tokens.MONO_FONT,
        size=tokens.FONT_XXS,
        color=theme.text_dim(),
        selectable=True,
    )
    log_box = ft.Container(
        content=ft.Column([log], scroll=ft.ScrollMode.AUTO, height=tokens.LOG_BOX_HEIGHT),
        bgcolor=ft.Colors.with_opacity(tokens.OPACITY_TEXT_HINT, theme.text()),
        border=ft.Border.all(tokens.HAIRLINE, theme.surface_alt()),
        border_radius=tokens.RADIUS_SM,
        padding=tokens.SPACE_SM,
    )
    dialog = ft.AlertDialog(
        title=ft.Row(
            [
                ft.Icon(ft.Icons.DESKTOP_WINDOWS, color=theme.primary(), size=tokens.ICON_MD),
                ft.Text(job.title, size=tokens.FONT_LG, weight=ft.FontWeight.BOLD),
            ],
            spacing=tokens.SPACE_SM,
        ),
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.ProgressRing(
                            width=tokens.PROGRESS_RING_MD,
                            height=tokens.PROGRESS_RING_MD,
                            stroke_width=tokens.PROGRESS_RING_STROKE_THIN,
                        ),
                        stage,
                    ],
                    spacing=tokens.SPACE_MD,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                log_box,
            ],
            spacing=tokens.SPACE_MD,
            tight=True,
            width=tokens.DIALOG_WIDTH,
        ),
        actions=[],
    )

    def _actions(current) -> list[ft.Control]:
        if current.active:
            return [
                ft.TextButton(
                    "Run in background",
                    icon=ft.Icons.VISIBILITY_OFF_ROUNDED,
                    on_click=lambda _e: page.pop_dialog(),
                ),
                ft.TextButton(
                    "Stop", on_click=lambda _e: page.run_task(methods.cancel_job, job_id)
                ),
            ]
        items: list[ft.Control] = []
        if current.status.value == "success" and current.kind == "desktop":
            items.append(
                ft.FilledButton(
                    "Open desktop",
                    on_click=lambda _e: (
                        page.pop_dialog(),
                        page.run_task(methods.open_job_desktop, job_id),
                    ),
                )
            )
        if current.status.value in ("failed", "cancelled", "interrupted"):
            items.append(
                ft.TextButton(
                    "Retry",
                    on_click=lambda _e: (
                        page.pop_dialog(),
                        page.run_task(methods.retry_job, job_id),
                    ),
                )
            )
        items.append(ft.TextButton("Close", on_click=lambda _e: page.pop_dialog()))
        return items

    last_status = {"value": None}

    async def _tick() -> None:
        while dialog.open:
            current = store.get(job_id)
            if current is None:
                break
            stage.value = current.stage or current.status.value
            log.value = "\n".join(current.tail)[-8000:] or "Starting…"
            status_value = current.status.value
            if status_value != last_status["value"]:
                last_status["value"] = status_value
                dialog.actions = _actions(current)
            try:
                stage.update()
                log.update()
                dialog.update()
            except RuntimeError:
                break
            await asyncio.sleep(0.5)

    dialog.actions = _actions(job)
    page.show_dialog(dialog)
    page.run_task(_tick)

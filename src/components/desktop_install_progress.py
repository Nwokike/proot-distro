"""Live desktop-install log with Stop (the FGS keeps it alive)."""

from __future__ import annotations

import threading
from collections import deque

import flet as ft

from core import theme, tokens


class _InstallProgress:
    """One running install: raw chunks in, bounded log text out."""

    def __init__(self, page: ft.Page, container: str, desktop_env: str) -> None:
        self.page = page
        self.container = container
        self.desktop_env = desktop_env
        self.cancelled = False
        self.session = None
        self._closed = False
        self._finished = False
        self._scheduled = False
        self._lock = threading.Lock()
        self._lines: deque[str] = deque(maxlen=400)

        self.spinner = ft.ProgressRing(
            width=tokens.PROGRESS_RING_SM,
            height=tokens.PROGRESS_RING_SM,
            stroke_width=tokens.PROGRESS_RING_STROKE,
        )
        self.status_icon = ft.Icon(
            ft.Icons.CHECK_CIRCLE_ROUNDED,
            size=tokens.ICON_MD,
            color=theme.ok(),
            visible=False,
        )
        self.stage = ft.Text(
            f"Installing {desktop_env}…",
            size=tokens.FONT_SM,
            color=theme.text(),
            expand=True,
        )
        self.log = ft.Text(
            "Starting…",
            font_family=tokens.MONO_FONT,
            size=tokens.FONT_XXS,
            color=theme.text_dim(),
            selectable=True,
        )
        log_box = ft.Container(
            content=ft.Column(
                controls=[self.log],
                scroll=ft.ScrollMode.AUTO,
                height=tokens.LOG_BOX_HEIGHT,
            ),
            bgcolor=ft.Colors.with_opacity(tokens.OPACITY_TEXT_HINT, theme.text()),
            border=ft.Border.all(tokens.HAIRLINE, theme.surface_alt()),
            border_radius=tokens.RADIUS_SM,
            padding=tokens.SPACE_SM,
        )
        self.dialog = ft.AlertDialog(
            modal=True,
            on_dismiss=self._dismiss,
            title=ft.Row(
                controls=[
                    ft.Icon(
                        ft.Icons.DESKTOP_WINDOWS,
                        color=theme.primary(),
                        size=tokens.ICON_MD,
                    ),
                    ft.Text(
                        f"Installing {desktop_env} in {container}",
                        size=tokens.FONT_LG,
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
                spacing=tokens.SPACE_SM,
            ),
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[self.spinner, self.status_icon, self.stage],
                        spacing=tokens.SPACE_MD,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    log_box,
                ],
                spacing=tokens.SPACE_MD,
                tight=True,
                width=min(tokens.DIALOG_WIDTH, 440),
            ),
            actions=[
                ft.TextButton(
                    "Run in background",
                    icon=ft.Icons.VISIBILITY_OFF_ROUNDED,
                    on_click=self._background,
                ),
                ft.TextButton("Stop", on_click=self._cancel),
            ],
        )
        page.show_dialog(self.dialog)

    def feed(self, data: bytes) -> None:
        """Called from the install worker thread with raw output."""
        if self._closed or self._finished:
            return
        self._lines.append(data.decode("utf-8", "replace"))
        with self._lock:
            if self._scheduled:
                return
            self._scheduled = True
        try:
            self.page.run_task(self._flush)
        except RuntimeError:
            pass

    async def _flush(self) -> None:
        with self._lock:
            self._scheduled = False
        if self._closed or self._finished:
            return
        self.log.value = "".join(self._lines)[-8000:]
        try:
            self.log.update()
        except RuntimeError:
            pass

    def on_start(self, session) -> None:
        self.session = session
        if self.cancelled:
            session.stop()

    def _dismiss(self, _e=None) -> None:
        self._closed = True

    def _background(self, _e=None) -> None:
        self._closed = True
        self.dialog.open = False
        try:
            self.dialog.update()
        except RuntimeError:
            pass

    def _cancel(self, _e=None) -> None:
        self.cancelled = True
        self.stage.value = "Stopping…"
        try:
            self.stage.update()
        except RuntimeError:
            pass
        if self.session is not None:
            self.session.stop()

    def finish(self, ok: bool, message: str, on_open=None) -> None:
        self._finished = True
        if self._closed:
            return
        self.stage.value = message
        self.spinner.visible = False
        self.status_icon.visible = True
        self.status_icon.name = (
            ft.Icons.CHECK_CIRCLE_ROUNDED if ok else ft.Icons.ERROR_OUTLINE_ROUNDED
        )
        self.status_icon.color = theme.ok() if ok else theme.warn()
        actions: list[ft.Control] = []
        if ok and on_open is not None:
            actions.append(
                ft.FilledButton(
                    "Open",
                    on_click=lambda _e: (self._close(), on_open()),
                )
            )
        actions.append(ft.TextButton("Close", on_click=self._close))
        self.dialog.actions = actions
        try:
            self.dialog.update()
        except RuntimeError:
            pass

    def _close(self, _e=None) -> None:
        self._closed = True
        try:
            if self.dialog.open:
                self.page.pop_dialog()
        except RuntimeError:
            pass


def show_desktop_install_progress(
    page: ft.Page, container: str, desktop_env: str
) -> _InstallProgress:
    """Open the live install dialog and return its job object."""
    return _InstallProgress(page, container, desktop_env)

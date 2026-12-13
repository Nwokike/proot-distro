"""Container file upload: stream from the picked path with real progress.

Kept apart from the other file-browser actions because the picker contract and
the chunked copy deserve their own module: Flet's ``with_data`` on a device
reads the entire file through the bridge, which stalls large uploads.
"""

from __future__ import annotations

import asyncio
import time

import flet as ft

from core import theme, tokens
from screens.formatting import format_size
from services import container_files_service


def _progress_body(name: str, done: int, total: int) -> ft.Column:
    """The dialog body for one file at a given byte count."""
    fraction = (done / total) if total else None
    if total:
        label = f"{format_size(done)} of {format_size(total)} · {int(done * 100 / total)}%"
    else:
        label = "Preparing…"
    return ft.Column(
        controls=[
            ft.Text(
                name,
                size=tokens.FONT_SM,
                weight=ft.FontWeight.W_500,
                max_lines=tokens.MAX_LINES_ONE,
                overflow=ft.TextOverflow.ELLIPSIS,
            ),
            ft.ProgressBar(
                value=fraction,
                color=theme.primary(),
                bgcolor=ft.Colors.with_opacity(tokens.OPACITY_MEDIUM, theme.primary()),
            ),
            ft.Text(label, size=tokens.FONT_XS, color=theme.text_dim()),
        ],
        spacing=tokens.SPACE_SM,
        tight=True,
    )


async def handle_upload(
    page: ft.Page,
    container: str,
    current_path: str,
    load_dir,
) -> None:
    """Copy picked files into the container with a live progress dialog.

    On Android the picker must NOT be asked for ``with_data``: Flet then reads
    the whole file through the bridge into one ``bytes`` object, so a 300 MB
    file stalls the UI and never gets a progress update. Colab passes
    ``with_data`` only on web; on a device it copies from the local path. The
    copy itself is chunked so progress is real and memory stays bounded.
    """
    from components.snack import show_snack

    picker = getattr(page, "file_picker", None)
    if picker is None:
        show_snack(page, "File picker is unavailable on this build")
        return
    picked = await picker.pick_files(
        dialog_title="Upload File into Container",
        allow_multiple=True,
        with_data=bool(getattr(page, "web", False)),
    )
    if not picked:
        return
    uploaded = 0
    for file in picked:
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Row(
                controls=[
                    ft.Icon(
                        ft.Icons.UPLOAD_FILE_ROUNDED,
                        color=theme.primary(),
                        size=tokens.ICON_MD,
                    ),
                    ft.Text(
                        f"Uploading to {container}",
                        size=tokens.FONT_MD,
                        weight=ft.FontWeight.W_600,
                    ),
                ],
                spacing=tokens.SPACE_SM,
            ),
            content=_progress_body(file.name, 0, 0),
        )
        page.show_dialog(dialog)

        async def _paint(done: int, total: int, _dialog=dialog, _name=file.name) -> None:
            _dialog.content = _progress_body(_name, done, total)
            try:
                _dialog.update()
            except Exception:
                # The dialog was dismissed mid-copy; the copy itself continues.
                pass

        last = [0.0]

        def _on_progress(done: int, total: int, _last=last) -> None:
            now = time.monotonic()
            if done < total and now - _last[0] < 0.2:
                return
            _last[0] = now
            # Called from the copy thread; run_task is thread-safe.
            page.run_task(_paint, done, total)

        try:
            if file.path is not None:
                await asyncio.to_thread(
                    container_files_service.copy_local_file_in,
                    container,
                    current_path,
                    file.path,
                    _on_progress,
                    file.name,
                )
            elif file.bytes is not None:
                # Web only (the picker has no filesystem path there).
                await asyncio.to_thread(
                    container_files_service.write_file_bytes,
                    container,
                    current_path,
                    file.name,
                    file.bytes,
                )
                await _paint(len(file.bytes), len(file.bytes))
            else:
                raise ValueError("the picker returned neither a path nor file content")
            uploaded += 1
        except Exception as exc:
            show_snack(page, f"Upload failed for {file.name}: {exc}")
        finally:
            try:
                # Close THIS dialog, not whatever is on top: another sheet may
                # have opened above it during the copy.
                dialog.open = False
                dialog.update()
            except Exception:
                pass
    if uploaded:
        show_snack(page, f"Uploaded {uploaded} file{'s' if uploaded != 1 else ''}")
    load_dir()

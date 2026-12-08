"""A real .desktop icon when the container has one; a house icon otherwise."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import flet as ft

from core import tokens


@lru_cache(maxsize=128)
def _read(path: str, mtime_ns: int) -> bytes | None:
    """Icon bytes, cached by path+mtimes; a stale path is a fallback, not an error."""
    _ = mtime_ns
    try:
        return Path(path).read_bytes()
    except OSError:
        return None


def app_icon(
    icon_path: str | None,
    *,
    size: int = tokens.APP_ICON_SIZE,
    fallback: ft.IconData = ft.Icons.APPS_ROUNDED,
    color: str | None = None,
) -> ft.Control:
    """Render the app's own icon (PNG/SVG bytes) or the existing generic icon."""
    if icon_path:
        try:
            stat = Path(icon_path).stat()
        except OSError:
            stat = None
        if stat is not None:
            data = _read(icon_path, stat.st_mtime_ns)
            if data:
                return ft.Image(
                    src=data,
                    width=size,
                    height=size,
                    fit=ft.BoxFit.CONTAIN,
                    border_radius=size // 6,
                    error_content=ft.Icon(fallback, size=size, color=color),
                )
    return ft.Icon(fallback, size=size, color=color)

"""Brand hero and the shared theme toggle."""

from __future__ import annotations

import functools

import flet as ft

from core import theme, tokens


@functools.lru_cache(maxsize=1)
def app_icon_svg() -> bytes:
    """The brand SVG as bytes."""
    from pathlib import Path

    src_root = Path(__file__).resolve().parents[1]
    for candidate in (
        src_root / "assets" / "icon.svg",
        Path.cwd() / "src" / "assets" / "icon.svg",
        Path.cwd() / "assets" / "icon.svg",
    ):
        if candidate.is_file():
            return candidate.read_bytes()
    return b""


def build_brand_hero(tagline: str | None = None) -> ft.Control:
    """The home hero: centered brand icon and optional tagline."""
    controls: list[ft.Control] = [
        ft.Container(height=tokens.SPACE_LG),
        ft.Image(
            src=app_icon_svg(),
            width=tokens.HERO_ICON_SIZE,
            height=tokens.HERO_ICON_SIZE,
            fit=ft.BoxFit.CONTAIN,
            # SRC_IN is required to recolor the artwork; color alone does not guarantee it.
            color=None if theme.is_light_theme() else theme.WHITE,
            color_blend_mode=ft.BlendMode.SRC_IN,
            error_content=ft.Icon(ft.Icons.TERMINAL, size=tokens.ICON_HERO),
        ),
    ]
    if tagline:
        controls.extend(
            [
                ft.Container(height=tokens.SPACE_SM),
                ft.Text(
                    tagline,
                    size=tokens.FONT_SM,
                    color=theme.text_dim(),
                    text_align=ft.TextAlign.CENTER,
                ),
            ]
        )
    controls.append(ft.Container(height=tokens.SPACE_XL))
    return ft.Container(
        content=ft.Column(
            controls=controls,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=tokens.SPACE_NONE,
        ),
    )

"""Shared widgets for the display sheets."""

from __future__ import annotations

import asyncio
import logging

import flet as ft

from core import layout, theme, tokens
from core.state import state

logger = logging.getLogger(__name__)


def _sheet_width(page: ft.Page) -> int:
    """Responsive dialog width (one definition: core.layout)."""
    return layout.sheet_size(page)[0]


def _dialog_height(page: ft.Page) -> int:
    """Bounded sheet height so tall options scroll instead of overflowing."""
    return layout.sheet_size(page)[1]


async def _stream_session_log(page: ft.Page, ctrl, container: str) -> None:
    """Tail the newest starting session's log into a command cell (worker-safe:
    log_tail is a thread deque; reads are fine from the event loop)."""

    controller = getattr(page, "_controller", None)
    manager = getattr(controller, "desk_manager", None)
    seen = 0
    while True:
        session = None
        if manager is not None:
            # StrEnum compares equal to its string value directly — no need to
            # go through the enum's name attribute (the house guard flags that
            # spelling as imperative-mutation syntax).
            starting = [s for s in manager.for_container(container) if s.status == "starting"]
            session = starting[0] if starting else None
        if session is not None:
            lines = list(session.log_tail)
            for line in lines[seen:]:
                ctrl.append_output(line)
            seen = len(lines)
        elif state.display_status != "starting":
            break  # the start is over (running/error) — no more polls
        await asyncio.sleep(0.4)


def _status_line(caps: dict) -> ft.Control:
    """The sheet's status dot — the display runs in the app, so it is always
    ready; the probed facts only matter to a full desktop session."""
    os_name = (caps.get("os") or {}).get("pretty_name", "") or "unknown distro"
    return ft.Row(
        controls=[
            ft.Container(
                width=tokens.STATUS_DOT_SM,
                height=tokens.STATUS_DOT_SM,
                border_radius=50,
                bgcolor=theme.ok(),
            ),
            ft.Text(
                f"Individual display ready · {os_name}",
                size=tokens.FONT_SM,
                color=theme.text_dim(),
            ),
        ],
        spacing=tokens.SPACE_XS,
    )


def _set_setting(key: str, value: object, on_change=None) -> None:
    state.display_settings = {**(state.display_settings or {}), key: value}
    if on_change is not None:
        try:
            on_change()
        except Exception:
            logger.debug("display settings persist failed", exc_info=True)


def _switch_row(label: str, key: str, default: bool, on_change=None) -> ft.Control:
    """House toggle (house scale + compact label) bound to a display setting."""
    from components.ui import switch_row

    return switch_row(
        label,
        bool((state.display_settings or {}).get(key, default)),
        lambda e: _set_setting(key, bool(e.control.value), on_change),
    )

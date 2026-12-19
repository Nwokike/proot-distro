"""Entry point — construct the controller, run it."""

from __future__ import annotations

import atexit
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)

# Register the in-memory ring buffer on the ROOT logger so every module's logs reach Settings diagnostics.
from core.logger_handler import in_memory_log_handler  # noqa: E402

logging.getLogger().addHandler(in_memory_log_handler)


def main(page) -> None:
    from app_controller import AppController

    controller = AppController(page)

    from core.theme import FONT_FILES

    page.fonts = FONT_FILES

    # A close/disconnect is not a shutdown: the foreground service keeps the process and its sessions alive until Exit.
    page.on_disconnect = lambda _e=None: None
    page.on_close = lambda _e=None: None

    def _on_brightness(_e=None) -> None:
        from core import theme

        theme.follow_platform_brightness(page)

    page.on_platform_brightness_change = _on_brightness
    page.on_app_lifecycle_state_change = lambda e: page.run_task(controller.on_lifecycle, e)
    page.on_route_change = lambda e: page.run_task(controller.on_route_change, e)
    page.on_error = lambda e: page.run_task(controller.on_page_error, e)
    page.on_media_change = lambda e: page.run_task(controller.on_media_change, e)
    page.on_keyboard_event = lambda e: page.run_task(controller.on_keyboard_event, e)

    # Android back: leave fullscreen, then leave the shell. Without this handler back closes the activity; the native X11 Activity handles its own.
    def _on_view_pop(_e) -> None:
        from core.state import state

        if state.terminal_fullscreen:
            state.terminal_fullscreen = False
            page.update()
        elif state.active_session:
            state.active_session = None
            page.update()

    page.on_view_pop = _on_view_pop

    atexit.register(controller.shutdown_sync)
    page.run_task(controller.init)


if __name__ == "__main__":
    # Assets sit next to this file when packaged (tool.flet.app.path = "src").
    assets = Path(__file__).resolve().parent / "assets"
    import flet as ft

    ft.run(main, assets_dir=str(assets) if assets.is_dir() else None)

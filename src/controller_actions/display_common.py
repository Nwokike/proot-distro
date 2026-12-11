"""Helpers shared by the display action mixins."""

from __future__ import annotations

import logging
import os

from core.state import state

logger = logging.getLogger(__name__)


def _tail_file_lines(path, max_bytes: int) -> list[str]:
    """The last `max_bytes` of a log as lines — a cold reopen must not read a
    whole multi-MB log just to show 200 lines."""
    try:
        with path.open("rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - max_bytes))
            data = fh.read()
    except OSError:
        return []
    return data.decode("utf-8", "replace").splitlines()


# In-flight probe dedup (error results are never cached — see probe_display).
_probing: set[str] = set()


def invalidate_display_support(container: str) -> None:
    """Drop the cached capability probe — call on remove/reset/rename."""
    if state.display_support and container in state.display_support:
        state.display_support = {k: v for k, v in state.display_support.items() if k != container}
    # The regenerable copies under cache/ must go too, or a recreated container
    # of the same name would show the previous one's desktops and apps.
    from core import probe_cache
    from services import proot_service

    probe_cache.drop("caps", container)
    probe_cache.drop("apps", container)
    proot_service.clear_icon_index()
    if state.detected_apps and container in state.detected_apps:
        state.detected_apps = {k: v for k, v in state.detected_apps.items() if k != container}

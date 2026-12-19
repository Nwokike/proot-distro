"""Display (X11) session actions: probe, start/stop, and view routing."""

from __future__ import annotations

import logging

from .desktop_actions import DesktopActionsMixin
from .display_apps import DisplayAppsMixin
from .display_common import _tail_file_lines, invalidate_display_support  # noqa: F401
from .display_launch import DisplayLaunchMixin
from .display_logs import DisplayLogsMixin
from .display_probe import DisplayProbeMixin
from .display_session import DisplaySessionMixin

logger = logging.getLogger(__name__)


class DisplayActions(
    DisplayAppsMixin,
    DisplayProbeMixin,
    DisplaySessionMixin,
    DisplayLaunchMixin,
    DisplayLogsMixin,
    DesktopActionsMixin,
):
    """The display actions, assembled from their focused mixins."""

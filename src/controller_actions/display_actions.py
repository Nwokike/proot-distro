"""Display (X11) session actions: probe, start/stop, view routing.

The DeskManager (desk_service) owns the guest processes — one per session key
`container:display`, so a container can run several displays at once (single
apps on :0, :1, :2…). This mixin owns the UI state and the FGS ref-count shared
with the terminal actions. The X server is Termux:X11's Xlorie, started by the
app as an app_process child; the display is the native `com.termux.x11`
Activity from the flet-x11 extension. Rendering/input preferences live in that
Activity's own settings screen.
"""

from __future__ import annotations

import logging

from .desktop_actions import DesktopActionsMixin
from .display_apps import DisplayAppsMixin
from .display_common import _tail_file_lines, invalidate_display_support  # noqa: F401
from .display_logs import DisplayLogsMixin
from .display_probe import DisplayProbeMixin
from .display_session import DisplaySessionMixin

logger = logging.getLogger(__name__)


class DisplayActions(
    DisplayAppsMixin,
    DisplayProbeMixin,
    DisplaySessionMixin,
    DisplayLogsMixin,
    DesktopActionsMixin,
):
    """The display actions, assembled from their focused mixins."""

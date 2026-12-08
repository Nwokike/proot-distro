"""The app's view of every Termux:X11 preference.

The table lives in ``x11_options_table`` and its type in ``x11_options_base``;
this module is the one import the UI and the prefs writer use.
"""

from __future__ import annotations

from .x11_options_base import (
    APP_DEFAULTS,
    EXTRA_KEYS,
    GROUP_ORDER,
    KEYBOARD,
    OTHER,
    OUTPUT,
    POINTER,
    USER_ACTIONS,
    X11Option,
    value_in,
)
from .x11_options_table import OPTIONS

BY_KEY: dict[str, X11Option] = {option.key: option for option in OPTIONS}


def options_for(group: str) -> tuple[X11Option, ...]:
    """Visible options in one upstream group, in upstream order."""
    return tuple(o for o in OPTIONS if o.group == group and not o.hidden)


__all__ = [
    "APP_DEFAULTS",
    "BY_KEY",
    "EXTRA_KEYS",
    "GROUP_ORDER",
    "KEYBOARD",
    "OPTIONS",
    "OTHER",
    "OUTPUT",
    "POINTER",
    "USER_ACTIONS",
    "X11Option",
    "options_for",
    "value_in",
]

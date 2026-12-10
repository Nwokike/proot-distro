"""Every Termux:X11 preference, with its upstream key, type and default.

This table is the app's single source of truth for the native display options.
It mirrors ``aar/lorie/src/main/res/xml/preferences.xml`` and the ``Prefs.java``
that the AAR generates from it: same keys, same defaults, same allowed values,
same platform/device conditions. Nothing here is a new option — the settings
screen renders this table, and values are written through Termux:X11's own
``CHANGE_PREFERENCE`` receiver so they apply to a live display.

The owner's rule (2026-12-08): show every option, choose the best default, do
not hardcode a subset.
"""

from __future__ import annotations

from dataclasses import dataclass

OUTPUT = "Output"
POINTER = "Pointer"
KEYBOARD = "Keyboard"
EXTRA_KEYS = "Extra keys"
USER_ACTIONS = "User actions"
OTHER = "Other"

GROUP_ORDER = (OUTPUT, POINTER, KEYBOARD, EXTRA_KEYS, USER_ACTIONS, OTHER)

# App-chosen first-run values, shown and editable like every other option.
APP_DEFAULTS: dict[str, object] = {"fullscreen": True, "PIP": True}


@dataclass(frozen=True)
class X11Option:
    key: str
    kind: str  # bool | int | string | list
    default: bool | int | str
    label: str
    group: str
    summary: str = ""
    choices: tuple[tuple[str, str], ...] = ()  # (stored value, shown label)
    minimum: int = 0
    maximum: int = 100
    step: int = 1
    suffix: str = ""
    visible_if: str = ""  # resolution:scaled/exact/custom, sdk:28, stylus, dex
    enabled_if: str = ""  # resolution:exact/custom, touchpad, touchpad-scaled, ...
    hidden: bool = False


_RESOLUTION_MODES = (
    ("native", "Native"),
    ("scaled", "Scaled"),
    ("exact", "Exact"),
    ("custom", "Custom"),
)

_RESOLUTIONS = tuple(
    (value, value)
    for value in (
        "320x200",
        "320x240",
        "352x288",
        "400x240",
        "640x350",
        "640x480",
        "800x480",
        "800x600",
        "1024x768",
        "1280x720",
        "1280x960",
        "1280x1024",
        "1400x1050",
        "1600x1024",
        "1600x1200",
        "1366x768",
        "1680x1050",
        "1920x1080",
        "1920x1200",
        "2048x1536",
        "2560x1600",
        "2560x2048",
        "3840x2160",
        "7680x4320",
    )
)

_ACTIONS = (
    ("no action", "No action"),
    ("toggle soft keyboard", "Toggle soft keyboard"),
    ("toggle additional key bar", "Toggle additional key bar"),
    ("open preferences", "Open preferences"),
    ("release pointer and keyboard capture", "Release pointer and keyboard capture"),
    ("toggle fullscreen", "Toggle fullscreen"),
    ("restart activity", "Restart activity"),
    ("exit", "Exit"),
)

_VOLUME_ACTIONS = (*_ACTIONS, ("send volume up", "Send volume up"))
_VOLUME_DOWN_ACTIONS = (*_ACTIONS, ("send volume down", "Send volume down"))
_MEDIA_ACTIONS = (*_ACTIONS, ("send media action", "Send media action"))


def value_in(option: X11Option, raw: object) -> bool:
    """True when ``raw`` is an allowed value for a list option."""
    if option.kind != "list":
        return True
    text = str(raw)
    return any(text == value for value, _label in option.choices)

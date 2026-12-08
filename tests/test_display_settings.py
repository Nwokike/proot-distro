"""The display settings dialog must build offline from the option table."""

from __future__ import annotations

import flet as ft

from screens.display_settings import _enabled, _visible, show_display_settings
from services.desk_service import x11_options


class _Page:
    width = 420
    height = 860

    def __init__(self) -> None:
        self.shown: list[ft.AlertDialog] = []

    def show_dialog(self, dialog: ft.AlertDialog) -> None:
        self.shown.append(dialog)

    def pop_dialog(self) -> None:
        pass


class _Methods:
    def show_snack(self, _text: str) -> None:
        pass

    def open_x11_settings(self, _key=None) -> None:
        pass


def test_dialog_builds_from_every_option():
    page = _Page()
    show_display_settings(page, _Methods())

    assert len(page.shown) == 1
    assert isinstance(page.shown[0], ft.AlertDialog)


def test_upstream_visibility_and_enable_rules():
    option = x11_options.BY_KEY["displayScale"]
    assert _visible(option, {"displayResolutionMode": "scaled"}, {})
    assert not _visible(option, {"displayResolutionMode": "native"}, {})

    stretch = x11_options.BY_KEY["displayStretch"]
    assert _enabled(stretch, {"displayResolutionMode": "exact"}, {})
    assert not _enabled(stretch, {"displayResolutionMode": "scaled"}, {})

    touchpad = x11_options.BY_KEY["scaleTouchpad"]
    assert _enabled(touchpad, {"touchMode": "1", "displayResolutionMode": "scaled"}, {})
    assert not _enabled(touchpad, {"touchMode": "3", "displayResolutionMode": "scaled"}, {})
    assert not _enabled(touchpad, {"touchMode": "1", "displayResolutionMode": "native"}, {})

    cutout = x11_options.BY_KEY["hideCutout"]
    assert _visible(cutout, {}, {"sdk": 28})
    assert not _visible(cutout, {}, {"sdk": 27})

    stylus = x11_options.BY_KEY["stylusIsMouse"]
    assert not _visible(stylus, {}, {"stylus": False})
    assert _visible(stylus, {}, {"stylus": True})

    auto = x11_options.BY_KEY["enableAccessibilityServiceAutomatically"]
    assert _enabled(auto, {"dexMetaKeyCapture": False}, {})
    assert not _enabled(auto, {"dexMetaKeyCapture": True}, {})

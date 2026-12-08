"""The inline display options panel must build offline from the table."""

from __future__ import annotations

import flet as ft

from core.state import DEFAULT_DISPLAY_SETTINGS, merge_display_settings
from screens.display_settings import _enabled, _visible, build_display_options_panel
from services.desk_service import x11_options


class _Page:
    width = 420
    height = 860


class _Methods:
    def show_snack(self, _text: str) -> None:
        pass


def test_microphone_starts_on_and_settings_are_versioned():
    assert DEFAULT_DISPLAY_SETTINGS["mic"] is True
    assert DEFAULT_DISPLAY_SETTINGS["_display_settings_version"] == 2


def test_old_mic_off_setting_is_migrated_but_a_versioned_choice_is_kept():
    migrated = merge_display_settings({"mic": False, "audio_pm": 1})
    assert migrated["mic"] is True
    assert migrated["_display_settings_version"] == 2
    assert migrated["audio_pm"] == 1

    chosen = merge_display_settings({"mic": False, "_display_settings_version": 2, "audio_pm": 0})
    assert chosen["mic"] is False
    assert chosen["audio_pm"] == 0


def test_panel_builds_from_every_option():
    panel = build_display_options_panel(_Page(), _Methods())

    assert isinstance(panel, ft.Column)
    assert panel.controls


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

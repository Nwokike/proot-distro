"""The X11 option table mirrors upstream and fails closed on bad writes."""

from __future__ import annotations

import sys
import types
from pathlib import Path

from services.desk_service import x11_options, x11_prefs


def test_keys_are_unique_and_grouped():
    keys = [option.key for option in x11_options.OPTIONS]
    assert len(keys) == len(set(keys))
    assert len(keys) == 53  # every stored preference in upstream preferences.xml
    assert set(x11_options.GROUP_ORDER) == {option.group for option in x11_options.OPTIONS}
    assert all(x11_options.options_for(group) for group in x11_options.GROUP_ORDER)


def test_defaults_fit_their_types():
    for option in x11_options.OPTIONS:
        if option.kind == "bool":
            assert isinstance(option.default, bool), option.key
        elif option.kind == "int":
            assert isinstance(option.default, int), option.key
            assert option.minimum <= option.default <= option.maximum, option.key
        elif option.kind == "list":
            assert option.choices, option.key
            values = [value for value, _label in option.choices]
            assert option.default in values, option.key
            assert len(values) == len(set(values)), option.key
        else:
            assert isinstance(option.default, str), option.key


def test_hidden_runtime_switch_is_not_rendered():
    visible = {option.key for option in x11_options.OPTIONS if not option.hidden}
    assert "additionalKbdVisible" not in visible


def test_read_stored_parses_the_shared_preferences_file(monkeypatch, tmp_path):
    prefs = tmp_path / "shared_prefs" / "ng.kiri.prootdistro_preferences.xml"
    prefs.parent.mkdir()
    prefs.write_text(
        '<?xml version="1.0" encoding="utf-8" standalone="yes" ?>\n'
        "<map>\n"
        '  <boolean name="fullscreen" value="true" />\n'
        '  <int name="displayScale" value="150" />\n'
        '  <string name="displayResolutionMode">scaled</string>\n'
        "</map>\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(x11_prefs, "_prefs_path", lambda: Path(prefs))

    stored = x11_prefs.read_stored()
    assert stored == {
        "fullscreen": True,
        "displayScale": 150,
        "displayResolutionMode": "scaled",
    }
    merged = x11_prefs.read_all()
    assert merged["fullscreen"] is True
    assert merged["displayScale"] == 150
    assert merged["forceOrientation"] == "auto"  # untouched default


def test_missing_file_uses_app_defaults(monkeypatch, tmp_path):
    monkeypatch.setattr(x11_prefs, "_prefs_path", lambda: tmp_path / "absent.xml")
    values = x11_prefs.read_all()
    assert values["fullscreen"] is True  # app-chosen default, shown in the UI
    assert values["PIP"] is True  # PiP on Home/Recents by default
    assert len(values) == len(x11_options.OPTIONS)


def test_custom_resolution_needs_positive_dimensions():
    option = x11_options.BY_KEY["displayResolutionCustom"]
    assert not x11_prefs._valid(option, "0x0")
    assert not x11_prefs._valid(option, "00x00")
    assert not x11_prefs._valid(option, "1600")
    assert x11_prefs._valid(option, "1600x900")


def test_apply_sends_the_receiver_broadcast_with_string_extras(monkeypatch, tmp_path):
    prefs = tmp_path / "shared_prefs" / "ng.kiri.prootdistro_preferences.xml"
    prefs.parent.mkdir()
    monkeypatch.setattr(x11_prefs, "_prefs_path", lambda: prefs)

    class FakeIntent:
        def __init__(self, action):
            self.action = action
            self.package = ""
            self.extras = {}

        def setPackage(self, package):
            self.package = package

        def putExtra(self, key, value):
            self.extras[key] = value

    class FakeActivity:
        def __init__(self):
            self.sent = []

        def getPackageName(self):
            return "ng.kiri.prootdistro"

        def sendBroadcast(self, intent):
            self.sent.append(intent)

    fake_jnius = types.ModuleType("jnius")
    fake_jnius.autoclass = lambda name: FakeIntent if name == "android.content.Intent" else None
    activity = FakeActivity()
    monkeypatch.setitem(sys.modules, "jnius", fake_jnius)
    monkeypatch.setattr(x11_prefs, "_activity", lambda: activity)
    monkeypatch.setattr(x11_prefs, "_schedule_reconcile", lambda _values: None)

    assert (
        x11_prefs.apply(
            {
                "fullscreen": True,
                "displayScale": 150,
                "displayResolutionMode": "scaled",
                "displayResolutionCustom": "1600x900",
            }
        )
        is True
    )
    intent = activity.sent[0]
    assert intent.action == x11_prefs.CHANGE_PREFERENCE
    assert intent.package == "ng.kiri.prootdistro"
    # Only the changed keys are re-applied; a false accessibility value would
    # make upstream shut its interceptor down on an unrelated change.
    assert set(intent.extras) == {
        "fullscreen",
        "displayScale",
        "displayResolutionMode",
        "displayResolutionCustom",
    }
    assert intent.extras["fullscreen"] == "true"
    assert intent.extras["displayScale"] == "150"
    assert intent.extras["displayResolutionMode"] == "scaled"
    assert intent.extras["displayResolutionCustom"] == "1600x900"


def test_apply_persists_values_for_reopen(monkeypatch, tmp_path):
    prefs = tmp_path / "shared_prefs" / "ng.kiri.prootdistro_preferences.xml"
    prefs.parent.mkdir()
    monkeypatch.setattr(x11_prefs, "_prefs_path", lambda: prefs)
    monkeypatch.setattr(x11_prefs, "_broadcast", lambda _values: True)
    monkeypatch.setattr(x11_prefs, "_schedule_reconcile", lambda _values: None)

    assert x11_prefs.apply(
        {
            "displayResolutionMode": "native",
            "forceOrientation": "auto",
            "fullscreen": True,
            "touchMode": "3",
        }
    )
    reopened = x11_prefs.read_all()
    assert reopened["displayResolutionMode"] == "native"
    assert reopened["forceOrientation"] == "auto"
    assert reopened["fullscreen"] is True
    assert reopened["touchMode"] == "3"


def test_migration_repairs_fixed_landscape_once(monkeypatch, tmp_path):
    prefs = tmp_path / "shared_prefs" / "ng.kiri.prootdistro_preferences.xml"
    prefs.parent.mkdir()
    prefs.write_text(
        '<?xml version="1.0" encoding="utf-8" standalone="yes" ?>\n'
        "<map>\n"
        '  <string name="displayResolutionMode">exact</string>\n'
        '  <string name="displayResolutionExact">1280x1024</string>\n'
        '  <string name="forceOrientation">landscape</string>\n'
        "</map>\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(x11_prefs, "_prefs_path", lambda: prefs)
    monkeypatch.setattr(x11_prefs, "_broadcast", lambda _values: True)
    monkeypatch.setattr(x11_prefs, "_schedule_reconcile", lambda _values: None)

    x11_prefs.migrate_stale()

    values = x11_prefs.read_all()
    assert values["displayResolutionMode"] == "native"
    assert values["forceOrientation"] == "auto"


def test_migration_resets_any_fixed_resolution(monkeypatch, tmp_path):
    prefs = tmp_path / "shared_prefs" / "ng.kiri.prootdistro_preferences.xml"
    prefs.parent.mkdir()
    prefs.write_text(
        '<?xml version="1.0" encoding="utf-8" standalone="yes" ?>\n'
        "<map>\n"
        '  <string name="displayResolutionMode">custom</string>\n'
        '  <string name="displayResolutionCustom">800x480</string>\n'
        "</map>\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(x11_prefs, "_prefs_path", lambda: prefs)
    monkeypatch.setattr(x11_prefs, "_broadcast", lambda _values: True)
    monkeypatch.setattr(x11_prefs, "_schedule_reconcile", lambda _values: None)

    x11_prefs.migrate_stale()

    assert x11_prefs.read_all()["displayResolutionMode"] == "native"


def test_ensure_defaults_writes_only_missing_keys(monkeypatch):
    applied: dict[str, object] = {}

    def _apply(values):
        applied.update(values)
        return True

    monkeypatch.setattr(x11_prefs, "_available", lambda: True)
    monkeypatch.setattr(x11_prefs, "apply", _apply)
    monkeypatch.setattr(x11_prefs, "read_stored", lambda: {})

    x11_prefs.ensure_defaults()

    assert applied == {"fullscreen": True, "PIP": True}

    applied.clear()
    monkeypatch.setattr(x11_prefs, "read_stored", lambda: {"fullscreen": False, "PIP": False})

    x11_prefs.ensure_defaults()

    assert applied == {}

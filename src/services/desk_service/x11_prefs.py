"""Read and write every native Termux:X11 preference.

The X11 Activity lives in its own ``:x11`` process. The host writes the
shared-preferences XML itself (the durable store), then sends the changed keys
through Termux:X11's own ``CHANGE_PREFERENCE`` receiver (the mechanism its
``termux-x11-preference`` command uses); the receiver runs in ``:x11`` and a
live display applies them immediately. Reads parse the XML from disk, so they
never see a stale cross-process cache.
"""

from __future__ import annotations

import logging
import os
import re
import threading
import xml.etree.ElementTree as ET
from pathlib import Path

from .x11_options import APP_DEFAULTS, BY_KEY, OPTIONS, value_in

logger = logging.getLogger(__name__)

CHANGE_PREFERENCE = "com.termux.x11.CHANGE_PREFERENCE"
_CUSTOM_RESOLUTION = re.compile(r"^[0-9]+x[0-9]+$")
_RECONCILE_DELAY_SEC = 0.6


def _activity():
    from flet_x11.paths import _activity as get_activity

    return get_activity()


def _prefs_path() -> Path:
    activity = _activity()
    data_dir = activity.getDataDir().getAbsolutePath()
    package = activity.getPackageName()
    return Path(str(data_dir)) / "shared_prefs" / f"{package}_preferences.xml"


def _secondary_prefs_path() -> Path:
    activity = _activity()
    data_dir = activity.getDataDir().getAbsolutePath()
    return Path(str(data_dir)) / "shared_prefs" / "secondary.xml"


def _available() -> bool:
    try:
        _prefs_path()
        return True
    except Exception:
        return False


def read_stored() -> dict[str, object]:
    """Values actually present in the file (typed); {} on desktop/error."""
    try:
        tree = ET.parse(_prefs_path())  # noqa: S314 - app-private prefs file
    except Exception as exc:
        logger.debug("x11 preferences unreadable: %s", exc)
        return {}
    stored: dict[str, object] = {}
    for node in tree.getroot():
        name = node.get("name")
        if not name:
            continue
        if node.tag == "boolean":
            stored[name] = node.get("value") == "true"
        elif node.tag == "int":
            try:
                stored[name] = int(node.get("value", "0"))
            except ValueError:
                continue
        elif node.tag == "string":
            stored[name] = node.text or ""
    return stored


def read_all() -> dict[str, object]:
    """Every option's effective value: stored where valid, else app default."""
    stored = read_stored()
    values: dict[str, object] = {}
    for option in OPTIONS:
        fallback = APP_DEFAULTS.get(option.key, option.default)
        value = stored.get(option.key, fallback)
        values[option.key] = value if _valid(option, value) else fallback
    return values


def _valid(option, value: object) -> bool:
    if option.kind == "bool":
        return isinstance(value, bool)
    if option.kind == "int":
        try:
            number = int(value)
        except (TypeError, ValueError):
            return False
        return int(option.minimum) <= number <= int(option.maximum)
    if option.kind == "list":
        return value_in(option, value)
    text = str(value)
    if option.key == "displayResolutionCustom":
        if not _CUSTOM_RESOLUTION.match(text):
            return False
        width, _, height = text.partition("x")
        return int(width) > 0 and int(height) > 0
    return True


def _wire(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _xml_tag(kind: str) -> str:
    return {"bool": "boolean", "int": "int"}.get(kind, "string")


def _write_xml(values: dict[str, object], path: Path | None = None) -> bool:
    """Update the real shared-preferences XML atomically.

    This is the persistence path: it parses the current file, updates only the
    option nodes, and replaces the file. It never uses the host process's
    SharedPreferences cache, so a later ``:x11`` write cannot clobber keys it
    did not see.
    """
    try:
        path = path or _prefs_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            tree = ET.parse(path)  # noqa: S314 - app-private prefs file
            root = tree.getroot()
        except FileNotFoundError:
            root = ET.Element("map")
            tree = ET.ElementTree(root)
        except (OSError, ET.ParseError) as exc:
            logger.warning("x11 preferences unwritable: %s", exc)
            return False
        if root.tag != "map":
            logger.warning("x11 preferences root is <%s>, not <map>", root.tag)
            return False
        nodes = {node.get("name"): node for node in root}
        for key, value in values.items():
            option = BY_KEY.get(key)
            if option is None:
                continue
            node = nodes.get(key)
            if node is None:
                node = ET.SubElement(root, _xml_tag(option.kind))
                node.set("name", key)
            else:
                node.tag = _xml_tag(option.kind)
            if option.kind == "bool":
                node.set("value", "true" if value else "false")
                node.text = None
            elif option.kind == "int":
                node.set("value", str(int(value)))
                node.text = None
            else:
                node.text = str(value)
                node.attrib.pop("value", None)
        tmp = path.with_name(path.name + ".tmp")
        tree.write(tmp, encoding="utf-8", xml_declaration=True)
        os.replace(tmp, path)
        return True
    except Exception as exc:
        logger.warning("x11 preferences write failed: %s", exc)
        return False


def _broadcast(values: dict[str, object]) -> bool:
    """Tell a running :x11 process about the new values (live apply)."""
    try:
        from jnius import autoclass

        activity = _activity()
        Intent = autoclass("android.content.Intent")
        intent = Intent(CHANGE_PREFERENCE)
        intent.setPackage(str(activity.getPackageName()))
        for key, value in values.items():
            intent.putExtra(key, _wire(value))
        activity.sendBroadcast(intent)
        return True
    except Exception as exc:
        logger.debug("x11 live apply unavailable: %s", exc)
        return False


def apply(values: dict[str, object]) -> bool:
    """Persist the options, then notify a live display.

    The XML is written first (the durable store), then only the changed values
    are broadcast through Termux:X11's ``CHANGE_PREFERENCE`` receiver. The
    receiver commits its own in-memory map later, so a short delayed check
    repairs the requested keys if that late commit clobbered them. Sending
    every value would re-apply unrelated input/orientation settings and make
    upstream treat a false accessibility-auto value as a shutdown request.
    """
    if not _available():
        return False
    for key, value in values.items():
        option = BY_KEY.get(key)
        if option is None or option.hidden or not _valid(option, value):
            logger.debug("x11 pref rejected: %s=%r", key, value)
            return False
        if (
            key == "enableAccessibilityServiceAutomatically"
            and value
            and not _can_write_secure_settings()
        ):
            logger.debug("x11 pref requires WRITE_SECURE_SETTINGS: %s", key)
            return False
    if not values:
        return True
    effective = read_all()
    effective.update(values)
    if not _write_xml(effective):
        return False
    if effective.get("storeSecondaryDisplayPreferencesSeparately"):
        _write_xml(values, _secondary_prefs_path())
    _broadcast(values)
    # The write is durable at this point. A live :x11 commit can land after
    # it, so always reconcile; an immediate mismatch is that late write, not
    # a failed save.
    _schedule_reconcile(dict(values))
    check = read_all()
    if not all(check.get(key) == value for key, value in values.items()):
        logger.info("x11 read-back differs; reconcile scheduled")
    return True


def _schedule_reconcile(values: dict[str, object]) -> None:
    try:
        timer = threading.Timer(_RECONCILE_DELAY_SEC, _reconcile, args=(values,))
        timer.daemon = True
        timer.start()
    except Exception as exc:
        logger.debug("x11 reconcile could not be scheduled: %s", exc)


def _reconcile(values: dict[str, object]) -> None:
    """Rewrite only the requested keys if a late :x11 commit reverted them."""
    try:
        check = read_all()
        if all(check.get(key) == value for key, value in values.items()):
            return
        if _write_xml(values):
            logger.info("x11 preferences reconciled after a late :x11 commit")
    except Exception as exc:
        logger.debug("x11 reconcile failed: %s", exc)


def _can_write_secure_settings() -> bool:
    try:
        from jnius import autoclass

        activity = _activity()
        context = autoclass("android.content.Context")
        granted = activity.checkSelfPermission("android.permission.WRITE_SECURE_SETTINGS")
        return granted == context.PERMISSION_GRANTED
    except Exception:
        return False


def extra_keys_default() -> str:
    """Termux:X11's built-in extra-key layout (the value its Reset writes)."""
    try:
        from jnius import autoclass

        return str(autoclass("com.termux.x11.utils.TermuxX11ExtraKeys").DEFAULT_IVALUE_EXTRA_KEYS)
    except Exception:
        return ""


def open_accessibility_settings() -> None:
    """The upstream ``enableAccessibilityService`` action, verbatim."""
    try:
        from jnius import autoclass

        activity = _activity()
        intent = autoclass("android.content.Intent")("android.settings.ACCESSIBILITY_SETTINGS")
        activity.startActivity(intent)
    except Exception as exc:
        logger.debug("accessibility settings unavailable: %s", exc)


def migrate_stale() -> None:
    """Repair the 1.3.0 test builds' fixed-resolution signatures, once.

    The resolution was written by older test builds or the native preferences
    UI; a fixed 1280x1024 screen is what makes a phone show a small landscape
    desktop. Explicit choices made after this migration are left alone."""
    try:
        marker = _prefs_path().parent / ".x11-migrated-130"
        if marker.exists():
            return
        stored = read_stored()
        updates: dict[str, object] = {}
        mode = stored.get("displayResolutionMode")
        try:
            scale = int(stored.get("displayScale", 100) or 100)
        except (TypeError, ValueError):
            scale = 0
        if mode in ("exact", "custom") or (mode == "scaled" and scale == 100):
            # Any fixed mode from the pre-1.3.0 test builds is exactly the
            # small-landscape bug; the user can choose Exact/Custom again.
            updates["displayResolutionMode"] = "native"
        if stored.get("forceOrientation") not in (None, "auto"):
            updates["forceOrientation"] = "auto"
        if updates and not apply(updates):
            return
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch()
    except Exception as exc:
        logger.debug("x11 migration skipped: %s", exc)


def ensure_defaults() -> None:
    """One-time first-run defaults and the 1.3.0 stale-pref migration."""
    if not _available():
        return
    migrate_stale()
    try:
        stored = read_stored()
    except Exception:
        return
    missing = {k: v for k, v in APP_DEFAULTS.items() if k not in stored}
    if missing:
        apply(missing)


def capabilities() -> dict[str, object]:
    """Device facts the upstream settings screen uses for visibility rules."""
    facts: dict[str, object] = {
        "sdk": 0,
        "stylus": False,
        "dex": False,
        "accessibility": False,
        "notification_permission": True,
    }
    try:
        from jnius import autoclass

        activity = _activity()
        version = autoclass("android.os.Build$VERSION")
        facts["sdk"] = int(version.SDK_INT)
        facts["dex"] = bool(autoclass("com.termux.x11.utils.SamsungDexUtils").available())
        try:
            facts["accessibility"] = bool(
                autoclass("com.termux.x11.utils.KeyInterceptor").isLaunched()
            )
        except Exception:
            pass
        if int(facts["sdk"]) >= 33:
            context = autoclass("android.content.Context")
            granted = activity.checkSelfPermission("android.permission.POST_NOTIFICATIONS")
            facts["notification_permission"] = granted == context.PERMISSION_GRANTED
        InputDevice = autoclass("android.view.InputDevice")
        for device_id in InputDevice.getDeviceIds():
            device = InputDevice.getDevice(int(device_id))
            if device is not None and device.supportsSource(InputDevice.SOURCE_STYLUS):
                facts["stylus"] = True
                break
    except Exception as exc:
        logger.debug("x11 capability probe unavailable: %s", exc)
    return facts

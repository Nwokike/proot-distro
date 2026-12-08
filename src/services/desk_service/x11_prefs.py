"""Read and write every native Termux:X11 preference.

The X11 Activity lives in its own ``:x11`` process, so the host cannot just
write SharedPreferences: it would update a different in-memory copy. Writes go
through Termux:X11's own ``CHANGE_PREFERENCE`` receiver (the mechanism its
``termux-x11-preference`` command uses); the receiver runs in ``:x11``, writes
the value and broadcasts the change, so a live display applies it immediately.
Reads parse the shared-preferences XML from disk, so they never see a stale
cross-process cache.
"""

from __future__ import annotations

import logging
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from .x11_options import APP_DEFAULTS, BY_KEY, OPTIONS, value_in

logger = logging.getLogger(__name__)

CHANGE_PREFERENCE = "com.termux.x11.CHANGE_PREFERENCE"
_CUSTOM_RESOLUTION = re.compile(r"^[0-9]+x[0-9]+$")


def _activity():
    from flet_x11.paths import _activity as get_activity

    return get_activity()


def _prefs_path() -> Path:
    activity = _activity()
    data_dir = activity.getDataDir().getAbsolutePath()
    package = activity.getPackageName()
    return Path(str(data_dir)) / "shared_prefs" / f"{package}_preferences.xml"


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
        except TypeError, ValueError:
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


def apply(values: dict[str, object]) -> bool:
    """Write the options through Termux:X11's ``:x11`` receiver.

    Writing from the host process would update a different in-memory
    SharedPreferences copy and a later commit could drop values written by the
    ``:x11`` process. The receiver runs in ``:x11``, writes there and broadcasts
    the change, so both the cache and a live Activity see it. Every key/value
    is validated first; the receiver has no error channel without a binder.
    """
    clean: dict[str, object] = {}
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
        clean[key] = value
    if not clean:
        return True
    try:
        from jnius import autoclass

        activity = _activity()
        Intent = autoclass("android.content.Intent")
        intent = Intent(CHANGE_PREFERENCE)
        intent.setPackage(str(activity.getPackageName()))
        for key, value in clean.items():
            intent.putExtra(key, _wire(value))
        activity.sendBroadcast(intent)
        return True
    except Exception as exc:
        logger.debug("x11 pref write unavailable: %s", exc)
        return False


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


def ensure_defaults() -> None:
    """One-time first-run defaults (``APP_DEFAULTS``); stored values win.

    Fullscreen is the app's chosen native-feel default and stays visible and
    editable in the Display settings screen like every other option."""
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

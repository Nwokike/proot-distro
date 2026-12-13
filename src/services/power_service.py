"""Android battery-optimization state and the exemption request."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def _activity():
    from flet_x11.paths import _activity as get_activity

    return get_activity()


def is_exempt() -> bool | None:
    """True when Android will not defer this app; None when unavailable."""
    try:
        from jnius import autoclass, cast

        activity = _activity()
        Context = autoclass("android.content.Context")
        autoclass("android.os.PowerManager")
        manager = cast(
            "android.os.PowerManager",
            activity.getSystemService(Context.POWER_SERVICE),
        )
        return bool(manager.isIgnoringBatteryOptimizations(activity.getPackageName()))
    except Exception as exc:
        logger.debug("battery optimization state unavailable: %s", exc)
        return None


def request_exemption() -> str:
    """Open Android's exemption dialog; fall back to the settings list."""
    try:
        from jnius import autoclass

        activity = _activity()
        Intent = autoclass("android.content.Intent")
        Settings = autoclass("android.provider.Settings")
        Uri = autoclass("android.net.Uri")
        try:
            intent = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS)
            intent.setData(Uri.parse(f"package:{activity.getPackageName()}"))
            activity.startActivity(intent)
            return "requested"
        except Exception:
            intent = Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS)
            activity.startActivity(intent)
            return "settings"
    except Exception as exc:
        logger.warning("battery optimization request failed: %s", exc)
        return "failed"

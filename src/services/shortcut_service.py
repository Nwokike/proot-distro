"""Android home-screen shortcuts for preset apps (pyjnius + AndroidX)."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

logger = logging.getLogger(__name__)

ACTION = "ng.kiri.prootdistro.LAUNCH_PRESET"
EXTRA = "ng.kiri.prootdistro.payload"
URI_SCHEME = "prootdistro"
URI_HOST = "launch"


def _payload_uri(payload: str) -> str:
    return f"{URI_SCHEME}://{URI_HOST}?payload={quote(payload)}"


def payload_from_uri(uri: str) -> dict | None:
    """Decode a shortcut deep link into its launch payload."""
    try:
        parsed = urlparse(uri or "")
        if parsed.scheme != URI_SCHEME or parsed.netloc != URI_HOST:
            return None
        raw = parse_qs(parsed.query).get("payload", [""])[0]
        data = json.loads(raw) if raw else None
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _activity():
    from flet_x11.paths import _activity as get_activity

    return get_activity()


def _icon(activity, icon_path: str | None):
    from jnius import autoclass

    IconCompat = autoclass("androidx.core.graphics.drawable.IconCompat")
    if icon_path:
        try:
            BitmapFactory = autoclass("android.graphics.BitmapFactory")
            bitmap = BitmapFactory.decodeFile(str(Path(icon_path)))
            if bitmap is not None:
                return IconCompat.createWithBitmap(bitmap)
        except Exception as exc:
            logger.debug("shortcut icon unavailable: %s", exc)
    return IconCompat.createWithResource(activity, activity.getApplicationInfo().icon)


def pin(
    *,
    shortcut_id: str,
    label: str,
    container: str,
    command: str,
    options: dict | None = None,
    icon_path: str | None = None,
) -> str | None:
    """Pin to the home screen, or add a dynamic shortcut; None on failure."""
    try:
        from jnius import autoclass

        activity = _activity()
        ShortcutManagerCompat = autoclass("androidx.core.content.pm.ShortcutManagerCompat")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        payload = json.dumps(
            {"container": container, "command": command, "options": options or {}},
            separators=(",", ":"),
        )
        intent = Intent()
        intent.setComponent(activity.getComponentName())
        intent.setAction(Intent.ACTION_VIEW)
        intent.setData(Uri.parse(_payload_uri(payload)))
        intent.putExtra(EXTRA, payload)
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        intent.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP)
        Builder = autoclass("androidx.core.content.pm.ShortcutInfoCompat$Builder")
        shortcut = (
            Builder(activity, str(shortcut_id))
            .setActivity(activity.getComponentName())
            .setShortLabel(str(label)[:40])
            .setLongLabel(str(label)[:80])
            .setIntent(intent)
            .setIcon(_icon(activity, icon_path))
            .build()
        )
        if ShortcutManagerCompat.isRequestPinShortcutSupported(activity):
            ShortcutManagerCompat.requestPinShortcut(activity, shortcut, None)
            return "pinned"
        ShortcutManagerCompat.pushDynamicShortcut(activity, shortcut)
        return "dynamic"
    except Exception as exc:
        logger.debug("shortcut pin failed: %s", exc)
        return None


def launch_payload() -> dict | None:
    """Read (and consume) the payload from the activity's launch intent."""
    try:
        activity = _activity()
        intent = activity.getIntent()
        if intent is None:
            return None
        raw = intent.getStringExtra(EXTRA)
        if not raw:
            return payload_from_uri(str(intent.getDataString() or ""))
        intent.removeExtra(EXTRA)
        data = json.loads(raw)
        return data if isinstance(data, dict) else None
    except Exception as exc:
        logger.debug("shortcut payload unavailable: %s", exc)
        return None

"""Android home-screen shortcuts for preset apps (framework ShortcutManager)."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import secrets
import threading
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

from core import storage_paths

logger = logging.getLogger(__name__)

ACTION = "ng.kiri.prootdistro.LAUNCH_PRESET"
EXTRA = "ng.kiri.prootdistro.payload"
URI_SCHEME = "prootdistro"
URI_HOST = "launch"
SIGNING_KEY_FILE = "shortcut.key"
_SECRET_LOCK = threading.Lock()
_LAST_DYNAMIC = ""


def _payload_uri(payload: str) -> str:
    return f"{URI_SCHEME}://{URI_HOST}?payload={quote(payload)}"


def _secret() -> str | None:
    """A per-install signing key in the app's private data directory.

    It is not in the APK and not in shared storage, so another app cannot
    forge a deep link that runs a command in the user's container.
    """
    with _SECRET_LOCK:
        path = storage_paths.data_root() / SIGNING_KEY_FILE
        try:
            if path.is_file():
                value = path.read_text(encoding="utf-8").strip()
                if len(value) >= 32:
                    return value
            path.parent.mkdir(parents=True, exist_ok=True)
            value = secrets.token_hex(32)
            path.write_text(value, encoding="utf-8")
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
            return value
        except OSError as exc:
            logger.warning("shortcut signing key unavailable: %s", exc)
            return None


def _body(payload: dict) -> str:
    return json.dumps(payload, separators=(",", ":"), sort_keys=True)


def signed_payload(payload: dict) -> str | None:
    """The JSON envelope a shortcut carries: payload + HMAC signature."""
    secret = _secret()
    if secret is None:
        return None
    body = _body(payload)
    signature = hmac.new(secret.encode(), body.encode(), hashlib.sha256).hexdigest()
    return json.dumps(
        {"payload": payload, "sig": signature},
        separators=(",", ":"),
        sort_keys=True,
    )


def _verify(raw: str) -> dict | None:
    try:
        data = json.loads(raw or "")
        if not isinstance(data, dict):
            return None
        payload = data.get("payload")
        signature = data.get("sig")
        if not isinstance(payload, dict) or not isinstance(signature, str):
            return None
        secret = _secret()
        if secret is None:
            return None
        expected = hmac.new(secret.encode(), _body(payload).encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected):
            return None
        return payload
    except Exception:
        return None


def payload_from_uri(uri: str) -> dict | None:
    """Decode a signed shortcut deep link into its launch payload."""
    try:
        parsed = urlparse(uri or "")
        if parsed.scheme != URI_SCHEME or parsed.netloc != URI_HOST:
            return None
        raw = parse_qs(parsed.query).get("payload", [""])[0]
        return _verify(raw)
    except Exception:
        return None


def _activity():
    from flet_x11.paths import _activity as get_activity

    return get_activity()


def _icon(activity, icon_path: str | None, res_name: str | None = None):
    """A bundled drawable, a real .desktop bitmap, else the app icon."""
    from jnius import autoclass

    Icon = autoclass("android.graphics.drawable.Icon")
    if res_name:
        try:
            res_id = activity.getResources().getIdentifier(
                str(res_name), "drawable", activity.getPackageName()
            )
            if res_id:
                logger.debug("shortcut icon: drawable %s", res_name)
                return Icon.createWithResource(activity.getPackageName(), int(res_id))
        except Exception as exc:
            logger.debug("shortcut drawable unavailable: %s", exc)
    if icon_path:
        try:
            BitmapFactory = autoclass("android.graphics.BitmapFactory")
            bitmap = BitmapFactory.decodeFile(str(Path(icon_path)))
            if bitmap is not None:
                logger.debug("shortcut icon: bitmap %s", icon_path)
                return Icon.createWithBitmap(bitmap)
        except Exception as exc:
            logger.debug("shortcut icon unavailable: %s", exc)
    try:
        icon = Icon.createWithResource(
            activity.getPackageName(), activity.getApplicationInfo().icon
        )
        logger.debug("shortcut icon: app icon")
        return icon
    except Exception as exc:
        logger.debug("shortcut app icon unavailable: %s", exc)
    try:
        icon = Icon.createWithResource("android", autoclass("android.R$drawable").sym_def_app_icon)
        logger.debug("shortcut icon: system fallback")
        return icon
    except Exception as exc:
        logger.warning("shortcut icon: none (%s)", exc)
        return None


def pin(
    *,
    shortcut_id: str,
    label: str,
    container: str,
    command: str,
    options: dict | None = None,
    icon_path: str | None = None,
) -> str | None:
    """Pin to the home screen, or add a dynamic shortcut; an error string on failure."""
    try:
        from jnius import autoclass

        command = str(command or "").strip()
        if not command:
            return "error: this preset has no command"
        label = str(label or "").strip() or Path(command.split()[0]).name or "App"
        activity = _activity()
        Build = autoclass("android.os.Build$VERSION")
        if int(Build.SDK_INT) < 26:
            return "error: shortcuts need Android 8.0 or newer"
        Context = autoclass("android.content.Context")
        manager = activity.getSystemService(Context.SHORTCUT_SERVICE)
        if manager is None:
            return "error: Android's shortcut manager is unavailable"
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        payload = signed_payload(
            {
                "container": container,
                "command": command,
                "options": options or {},
                "direct": True,
            }
        )
        if payload is None:
            return "error: the shortcut signing key is unavailable"
        intent = Intent()
        intent.setComponent(activity.getComponentName())
        intent.setAction(Intent.ACTION_VIEW)
        # The signed payload travels in the intent data URI. A Bundle extra is
        # rejected by ShortcutInfo's PersistableBundle (char[] is not a
        # persistable type), so no putExtra here.
        intent.setData(Uri.parse(_payload_uri(payload)))
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        intent.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP)
        Builder = autoclass("android.content.pm.ShortcutInfo$Builder")
        builder = (
            Builder(activity)
            .setId(str(shortcut_id))
            .setActivity(activity.getComponentName())
            .setShortLabel(label[:40])
            .setLongLabel(label[:80])
            .setIntent(intent)
        )
        icon = _icon(activity, icon_path)
        if icon is not None:
            builder = builder.setIcon(icon)
        shortcut = builder.build()
        if manager.isRequestPinShortcutSupported():
            manager.requestPinShortcut(shortcut, None)
            return "pinned"
        manager.pushDynamicShortcut(shortcut)
        return "dynamic"
    except Exception as exc:
        logger.warning("shortcut pin failed: %s", exc)
        return f"error: {str(exc)[:200] or exc.__class__.__name__}"


def sync_dynamic(actions: list[dict]) -> str:
    """Publish the launcher long-press actions (Terminal/Desktop per container).

    Types are app-generated and signed; the intent data URI is the same one a
    pinned shortcut uses, so cold/warm delivery needs no new receiver."""
    global _LAST_DYNAMIC
    signature = json.dumps(actions, sort_keys=True, separators=(",", ":"))
    if signature == _LAST_DYNAMIC:
        return "unchanged"
    try:
        from jnius import autoclass, cast

        activity = _activity()
        Context = autoclass("android.content.Context")
        manager = activity.getSystemService(Context.SHORTCUT_SERVICE)
        if manager is None:
            return "error: Android's shortcut manager is unavailable"
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        Builder = autoclass("android.content.pm.ShortcutInfo$Builder")
        ArrayList = autoclass("java.util.ArrayList")
        limit = int(manager.getMaxShortcutCountPerActivity() or 5)
        shortcuts = ArrayList()
        icons: dict[str, object] = {}
        for action in actions[:limit]:
            payload = signed_payload(action.get("payload") or {})
            if payload is None:
                return "error: the shortcut signing key is unavailable"
            res_name = str(action.get("icon") or "")
            if res_name not in icons:
                icons[res_name] = _icon(activity, None, res_name or None)
            intent = Intent()
            intent.setComponent(activity.getComponentName())
            intent.setAction(Intent.ACTION_VIEW)
            intent.setData(Uri.parse(_payload_uri(payload)))
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            intent.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP)
            builder = (
                Builder(activity)
                .setId(str(action["id"]))
                .setShortLabel(str(action["label"])[:40])
                .setLongLabel(str(action["label"])[:80])
                .setIntent(intent)
            )
            icon = icons[res_name]
            if icon is not None:
                builder = builder.setIcon(icon)
            shortcuts.add(builder.build())
        manager.setDynamicShortcuts(cast("java.util.List", shortcuts))
        _LAST_DYNAMIC = signature
        return "synced"
    except Exception as exc:
        logger.warning("dynamic shortcuts failed: %s", exc)
        return f"error: {str(exc)[:200] or exc.__class__.__name__}"


def _clear_intent_data(intent, activity=None) -> None:
    """Drop a consumed prootdistro launch URI from the Activity intent."""
    try:
        data = str(intent.getDataString() or "")
    except Exception:
        return
    if not data.startswith(f"{URI_SCHEME}://{URI_HOST}"):
        return
    try:
        intent.setData(None)
        if activity is not None:
            activity.setIntent(intent)
    except Exception as exc:
        logger.debug("shortcut intent clear failed: %s", exc)


def clear_launch_intent() -> None:
    """Consume the current shortcut URI so a resume cannot replay it."""
    try:
        activity = _activity()
        intent = activity.getIntent()
        if intent is not None:
            _clear_intent_data(intent, activity)
    except Exception as exc:
        logger.debug("shortcut intent unavailable: %s", exc)


def launch_payload() -> dict | None:
    """Read (and consume) the payload from the activity's launch intent."""
    try:
        activity = _activity()
        intent = activity.getIntent()
        if intent is None:
            return None
        raw = None
        try:
            raw = intent.getStringExtra(EXTRA)
        except Exception:
            # Older shortcuts stored a char[] extra; fall through to the URI.
            raw = None
        if raw:
            intent.removeExtra(EXTRA)
            return _verify(str(raw))
        payload = payload_from_uri(str(intent.getDataString() or ""))
        if payload is not None:
            _clear_intent_data(intent, activity)
        return payload
    except Exception as exc:
        logger.debug("shortcut payload unavailable: %s", exc)
        return None


def close_app_screen() -> bool:
    """Remove the app's own task from the screen. The foreground service keeps
    the process, and with it every display, shell and install job, running."""
    try:
        _activity().finishAndRemoveTask()
        return True
    except Exception as exc:
        logger.warning("could not close the app screen: %s", exc)
        return False

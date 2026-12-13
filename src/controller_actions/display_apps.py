"""App detection for the display surfaces (Display tab + sheet presets).

Split out of display_session.py (file-size rule). The scan is host-side (the
container's own .desktop entries) with a `command -v` fallback for minimal
images, and it is refreshed in place: the Display tab and the sheet show a
spinner and a refresh button, and a list older than APPS_STALE_AFTER_SEC is
re-scanned in the background so an app installed inside a running container
appears without restarting the app (owner ruling 2026-11-17).
"""

from __future__ import annotations

import logging
from pathlib import Path

from core.state import state

logger = logging.getLogger(__name__)

# In-flight app scans per container (renders fire probe_apps freely; one scan
# runs at a time so a repaint loop cannot spawn parallel proot commands).
_PROBING_APPS: set[str] = set()


class DisplayAppsMixin:
    # A container's app list is re-scanned in the background once it is this
    # old, so an app installed inside a running container appears by itself.
    APPS_STALE_AFTER_SEC = 60.0

    async def pin_shortcut(
        self,
        container: str,
        label: str,
        command: str,
        options: dict | None = None,
        icon_path: str | None = None,
    ) -> None:
        """Pin a preset/detected app to the Android home screen."""
        import asyncio
        import hashlib

        from services import shortcut_service

        if not any(row.get("name") == container for row in (state.containers or [])):
            self.show_snack(f"This Linux was removed: {container}")
            return
        # Android's BitmapFactory cannot decode the SVG the resolver prefers
        # for the UI. Re-scan once for an existing-but-unusable icon (missing
        # file, .svg, or a stale path) and take the best raster variant.
        usable = (
            icon_path and Path(icon_path).is_file() and Path(icon_path).suffix.lower() != ".svg"
        )
        if not usable:
            await self.probe_apps(container, force=True)
            base_command = command.replace(" --no-sandbox", "").strip()
            for app in (state.detected_apps or {}).get(container, []):
                if str(app.get("cmd") or "") in (command, base_command):
                    icon_path = app.get("icon_raster") or app.get("icon") or icon_path
                    break
        shortcut_id = "pd:" + hashlib.sha256(f"{container}\0{command}".encode()).hexdigest()[:24]
        result = await asyncio.to_thread(
            shortcut_service.pin,
            shortcut_id=shortcut_id,
            label=label,
            container=container,
            command=command,
            options=options or {},
            icon_path=icon_path,
        )
        if result == "pinned":
            self.show_snack("confirm the shortcut on your home screen")
        elif result == "dynamic":
            self.show_snack("shortcut added to the app's long-press menu")
        elif isinstance(result, str) and result.startswith("error:"):
            self.show_snack(f"could not add the shortcut: {result[6:].strip()}")
        else:
            self.show_snack("could not add the shortcut: the system returned no reason")

    async def launch_shortcut(self, payload: dict | None = None) -> None:
        """Run a preset delivered by a pinned shortcut, if any.

        A cold start delivers the same payload twice (the intent extra and the
        deep-link route). A running or starting copy of the same command is
        resumed instead of started again, which also makes a repeated tap on a
        pinned shortcut focus the window the user already has."""
        import asyncio

        from services import desk_service, shortcut_service

        if getattr(self, "_shutting_down", False):
            return
        if payload is None:
            payload = await asyncio.to_thread(shortcut_service.launch_payload)
        if not payload:
            payload = getattr(self, "_pending_shortcut", None)
            self._pending_shortcut = None
        if not payload:
            return
        if not state.app_ready:
            # A route event can arrive before init() has loaded containers;
            # keep it and launch after the first render.
            self._pending_shortcut = payload
            return
        self._pending_shortcut = None
        # Consume the Activity's shortcut URI even when the route delivered the
        # payload: otherwise the next resume reads it and relaunches the app.
        await asyncio.to_thread(shortcut_service.clear_launch_intent)
        kind = str(payload.get("kind") or "")
        container = str(payload.get("container") or "")
        command = str(payload.get("command") or "")
        if kind == "new-terminal":
            names = [str(row.get("name") or "") for row in (state.containers or [])]
            names = [name for name in names if name]
            if not names:
                self.show_snack("install a Linux container first")
                return
            await self.open_session(names[0])
            return
        if kind:
            if not any(row.get("name") == container for row in (state.containers or [])):
                self.show_snack(f"This Linux was removed: {container}")
                return
            if kind == "shell":
                await self.open_session(container)
                return
            if kind == "open":
                # A Desktop <container> action says "desktop", so a missing
                # recipe offers the installer instead of silently opening a
                # terminal under a desktop label. Legacy Open actions keep the
                # old desktop-or-terminal fallback.
                if payload.get("desktop") or self.desktop_recipe(container) is not None:
                    await self.open_desktop(container)
                else:
                    await self.open_session(container)
                return
        if not container or not command:
            return
        if not any(row.get("name") == container for row in (state.containers or [])):
            self.show_snack(f"This Linux was removed: {container}")
            return
        for session in self.desk_manager.for_container(container):
            if session.app_command != command:
                continue
            if session.status is desk_service.DeskStatus.RUNNING:
                await self.resume_display(session.key)
                return
            if session.status is desk_service.DeskStatus.STARTING:
                return
        options = payload.get("options")
        await self.start_display(
            container,
            app_command=command,
            options=options if isinstance(options, dict) else None,
        )

    async def on_route_change(self, e) -> None:
        """Handle a prootdistro:// deep link (cold or warm) from a shortcut."""
        from services import shortcut_service

        route = str(getattr(e, "route", "") or self.page.route or "")
        is_launch = route.startswith("/launch") or route.startswith("prootdistro://launch")
        if route.startswith("/launch"):
            route = "prootdistro://launch" + route[len("/launch") :]
        elif route.startswith("/"):
            route = f"prootdistro://launch{route}"
        payload = shortcut_service.payload_from_uri(route)
        if payload:
            await self.launch_shortcut(payload)
        elif is_launch and "payload=" in route:
            self.show_snack("this shortcut is out of date; add it again from Apps")

    async def probe_apps(self, container: str, force: bool = False) -> None:
        """Detect the preset GUI apps this container actually has.

        Primary source: the container's own .desktop files, read host-side (no
        proot spawn, real application names). Fallback for minimal images that
        register nothing: a `command -v` probe of the bundled preset list.

        `force=True` (the refresh button) bypasses BOTH caches. Otherwise the
        in-memory list is reused while younger than APPS_STALE_AFTER_SEC, and
        the disk TTL cache covers cold starts. Concurrent calls for the same
        container collapse into one scan."""
        import asyncio
        import time

        from core import probe_cache
        from core.constants import APP_PRESETS
        from services import proot_service, session_service

        now = time.monotonic()
        detected = dict(state.detected_apps or {})
        stamps = dict(state.detected_apps_at or {})
        previous = list(detected.get(container) or [])
        if force:
            probe_cache.drop("apps", container)
            # The in-process name->path index is keyed by directory stamps; a
            # force refresh must not reuse a stale index from before an install.
            proot_service.clear_icon_index()
            detected.pop(container, None)
        elif container in detected and now - stamps.get(container, 0) < self.APPS_STALE_AFTER_SEC:
            return
        if container in _PROBING_APPS:
            return
        if not force and container not in detected:
            disk = probe_cache.load("apps", container)
            if isinstance(disk, list):
                detected[container] = disk
                stamps[container] = now
                state.detected_apps = detected
                state.detected_apps_at = stamps
                return

        _PROBING_APPS.add(container)
        scan_failed = False
        try:
            found = await asyncio.to_thread(proot_service.guest_desktop_apps, container)
        except Exception as exc:
            logger.debug("desktop-app scan failed for %s: %s", container, exc)
            found = []
            scan_failed = True
        finally:
            _PROBING_APPS.discard(container)

        if not found:
            errors = {"count": 0}

            async def _one(label: str, cmd: str) -> dict | None:
                try:
                    result = await asyncio.wait_for(
                        asyncio.to_thread(
                            session_service.command_capture,
                            container,
                            ["/bin/sh", "-c", f"command -v {cmd}"],
                            timeout=10.0,
                        ),
                        timeout=12.0,
                    )
                except Exception as exc:
                    logger.debug("app probe for %s/%s failed: %s", container, cmd, exc)
                    errors["count"] += 1
                    return None
                if result.get("ok") and result.get("output", "").strip():
                    return {"label": label, "cmd": cmd}
                return None

            found = [
                item
                for item in await asyncio.gather(*(_one(label, cmd) for label, cmd in APP_PRESETS))
                if item is not None
            ]
            # Every probe ERRORED (as opposed to a clean "not installed"): the
            # answer is unknown, so keep the previous list and do not pin an
            # empty answer in the cache.
            if errors["count"] == len(APP_PRESETS) or (scan_failed and errors["count"]):
                if force:
                    detected[container] = found
                stamps[container] = now
                state.detected_apps = detected
                state.detected_apps_at = stamps
                return
        if force:
            merged = found
        else:
            # A partial/timeout scan must not make an app disappear from the
            # list; merge by command and let the explicit Refresh replace it.
            by_cmd = {
                str(item.get("cmd")): item
                for item in previous
                if isinstance(item, dict) and item.get("cmd")
            }
            for item in found:
                if isinstance(item, dict) and item.get("cmd"):
                    by_cmd[str(item["cmd"])] = item
            merged = list(by_cmd.values())
        probe_cache.store("apps", container, merged)
        detected[container] = merged
        stamps[container] = now
        state.detected_apps = detected
        state.detected_apps_at = stamps

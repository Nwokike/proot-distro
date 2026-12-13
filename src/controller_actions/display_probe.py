"""Container probing, guest ssh and the mic grant."""

from __future__ import annotations

import asyncio
import logging

from core import probe_cache
from core.state import state
from services import proot_service

from .display_common import _probing

logger = logging.getLogger(__name__)


class DisplayProbeMixin:
    async def probe_display(self, container: str, force: bool = False) -> None:
        """Cache the container's rootfs capability probe in state.display_support.

        Two layers: the in-memory observable for this page session, and a
        short-TTL copy under the regenerable cache root so a cold start paints
        the cards instantly instead of walking the rootfs again. Failures are
        NOT cached — the next mount re-probes. In-flight probes dedup via a set
        so a render loop never spawns parallel proot commands."""
        if state.display_support is None:
            state.display_support = {}
        if force:
            probe_cache.drop("caps", container)
            state.display_support = {
                key: value
                for key, value in (state.display_support or {}).items()
                if key != container
            }
        cached = state.display_support.get(container)
        if cached is not None and "error" not in cached and "desktops" in cached:
            state.display_support = {
                **(state.display_support or {}),
                container: self._overlay_desktop_selection(container, cached),
            }
            return
        if container in _probing:
            return
        disk = probe_cache.load("caps", container)
        if isinstance(disk, dict) and "error" not in disk and "desktops" in disk:
            disk = self._overlay_desktop_selection(container, disk)
            state.display_support = {**(state.display_support or {}), container: disk}
            return
        _probing.add(container)
        try:
            caps = await asyncio.to_thread(proot_service.guest_capabilities, container)
            caps = self._overlay_desktop_selection(container, caps)
        except Exception as exc:
            message = str(exc).strip().splitlines()[0][:200] or exc.__class__.__name__
            logger.warning("display probe failed for %s: %s", container, message)
            # Keep the failure visible without pretending the distro has no
            # supported package manager; not put in the disk cache, so the
            # next explicit probe retries.
            state.display_support = {
                **(state.display_support or {}),
                container: {"error": message},
            }
            return
        finally:
            _probing.discard(container)
        probe_cache.store("caps", container, caps)
        # REASSIGN: nested dict-item mutation does not notify the observable,
        # so the distro card's labels never flipped.
        state.display_support = {**(state.display_support or {}), container: caps}
        # A fresh probe may reveal (or lose) a desktop; republish the launcher
        # long-press actions so Desktop <container> appears with it.
        await self.sync_shortcuts()

    async def _ensure_mic_permission(self) -> bool:
        """Obtain the RECORD_AUDIO runtime grant through Flet's official
        AudioRecorder service (`has_permission()` requests it when needed)
        BEFORE the display's PulseAudio daemon starts. If that service is
        missing, accept an existing OS grant rather than disabling a working
        mic. A denied/absent service degrades audio only."""
        recorder = getattr(self, "mic_recorder", None)
        if recorder is not None:
            try:
                return bool(await recorder.has_permission())
            except Exception as exc:
                logger.debug("mic permission check failed: %s", exc)
        try:
            from flet_x11.paths import _activity
            from jnius import autoclass

            activity = _activity()
            context = autoclass("android.content.Context")
            granted = activity.checkSelfPermission("android.permission.RECORD_AUDIO")
            return granted == context.PERMISSION_GRANTED
        except Exception as exc:
            logger.debug("mic permission fallback failed: %s", exc)
            return False

    # ── routing ───────────────────────────────────────────────────────────────

    def _display_caps(self, container: str) -> dict:
        return (state.display_support or {}).get(container) or {}

"""Opening, leaving and closing guest shells."""

from __future__ import annotations

import asyncio
import logging

from core.state import state
from services import user_service

from ._common import _reason

logger = logging.getLogger(__name__)


class SessionOpenMixin:
    async def open_session(self, container: str) -> None:
        """Open a NEW shell on the container (multi-shell; no ad on open).
        In-flight guard: a double-tap must not open two shells."""
        if getattr(self, "_shutting_down", False):
            return
        opening = getattr(self, "_opening_sessions", None)
        if opening is None:
            opening = self._opening_sessions = set()
        if container in opening:
            self.show_snack(f"already opening a shell on {container}…")
            return
        opening.add(container)
        try:
            await self._open_session_impl(container)
        finally:
            opening.discard(container)

    def _display_env_for(self, container: str) -> dict[str, str]:
        """A running display's guest environment for a NEW shell — DISPLAY and
        PULSE_SERVER (the X server listens on a Unix socket; there is no
        xauth file) — so GUI apps launched from any shell reach the display
        (device 2026-11-14: `firefox` → "no DISPLAY"). Empty when no display
        runs (plain shell), and never fatal on lookup errors."""
        manager = getattr(self, "desk_manager", None)
        if manager is None:
            return {}
        try:
            return manager.guest_display_env(container)
        except Exception as exc:
            logger.debug("display env lookup failed for %s: %s", container, exc)
            return {}

    def _shell_env_for(self, container: str) -> dict[str, str]:
        """A running display's env for a NEW shell.

        The user's defaults and overrides are already applied by the argv
        hardening; the display's DISPLAY/PULSE_SERVER must win over any stale
        value."""
        return self._display_env_for(container)

    async def _open_session_impl(self, container: str) -> None:
        state.session_error = ""
        # If an image ref was passed instead of a container name (e.g.
        # 'archlinux/archlinux'), resolve it to the actual installed container.
        if "/" in container:
            containers = await asyncio.to_thread(self.proot.list_containers)
            match = next(
                (c["name"] for c in containers if c.get("image") == container),
                container.rsplit("/", 1)[-1],
            )
            container = match
        try:
            user = user_service.resolve_user(container)
            entry = await self.session_manager.open(
                container,
                options={"user": user} if user != "root" else None,
                extra_env=self._shell_env_for(container),
            )
        except Exception as exc:
            state.session_error = f"could not open {container}: {_reason(exc)}"
            self.show_snack(state.session_error)
            logger.exception("Could not open shell for %s", container)
            return
        state.active_session = entry.key
        await self._update_fgs()
        # Interstitial at the natural break of opening a shell (allowed by
        # AdMob placement rules — terminal-adjacent breaks only, never mid-type).
        await self.ad_service.show_interstitial()

    async def open_session_with_options(self, container: str, opts: dict) -> None:
        """Open a NEW shell with the upstream login options (100% proot-distro
        wrap: user, work-dir, env, bind, shared tmp/home, fix-low-ports,
        isolated). Same flow as open_session otherwise."""
        if getattr(self, "_shutting_down", False):
            return
        state.session_error = ""
        opts = dict(opts or {})
        opts.setdefault("user", user_service.resolve_user(container))
        shell_problem = await user_service.apply_shell_option(container, opts)
        if shell_problem:
            self.show_snack(shell_problem)
            return
        try:
            entry = await self.session_manager.open(
                container, options=opts, extra_env=self._shell_env_for(container)
            )
        except Exception as exc:
            state.session_error = f"could not open {container}: {_reason(exc)}"
            self.show_snack(state.session_error)
            # Never re-raise: an exception out of a page.run_task handler lands
            # in Flet's future callback and becomes a page-error storm.
            logger.exception("Could not open shell (options) for %s", container)
            return
        state.active_session = entry.key
        await self._update_fgs()
        await self.ad_service.show_interstitial()

    async def leave_session(self) -> None:
        state.active_session = None
        await self.ad_service.show_interstitial()

    async def close_session(self, session_key: str) -> None:
        await asyncio.to_thread(self.session_manager.close, session_key)
        if state.active_session == session_key:
            state.active_session = None
        await self._update_fgs()  # stops only when no shells AND no displays remain
        await self.ad_service.show_interstitial()

    async def shutdown(self, *, terminate: bool = True) -> None:
        """The one teardown path: displays, shells, audio, FGS, notifications."""
        if getattr(self, "_shutting_down", False):
            return
        self._shutting_down = True
        await self._persist_display_settings()
        store = getattr(self, "install_jobs", None)
        if store is not None:
            for job in store.active():
                try:
                    store.cancel(job.id)
                except Exception as exc:
                    logger.debug("install job teardown failed: %s", exc)
        manager = getattr(self, "desk_manager", None)
        if manager is not None:
            try:
                await manager.stop_all()
            except Exception as exc:
                logger.warning("display teardown failed: %s", exc)
        try:
            await asyncio.to_thread(self.session_manager.close_all)
        except Exception as exc:
            logger.warning("shell teardown failed: %s", exc)
        self._wakelock(False)
        try:
            await self._stop_fgs()
        except Exception as exc:
            logger.debug("FGS teardown failed: %s", exc)
        notifications = getattr(self, "notifications", None)
        if notifications is not None:
            try:
                await notifications.cancel_all()
            except Exception as exc:
                logger.debug("notification cleanup failed: %s", exc)
        ads = getattr(self, "ad_service", None)
        if ads is not None:
            try:
                await ads.close()
            except Exception as exc:
                logger.debug("ad cleanup failed: %s", exc)
        await self._persist_display_settings()
        if terminate:
            try:
                from jnius import autoclass

                Process = autoclass("android.os.Process")
                Process.killProcess(Process.myPid())
            except Exception:
                import os

                os._exit(0)

    def shutdown_sync(self) -> None:
        """Atexit teardown: synchronous only.

        Scheduling asyncio work (or page.run_task/wakelock) here runs after the
        interpreter starts shutting down and raises "cannot schedule new
        futures". The normal in-app shutdown does the async services; this only
        guarantees the X servers and guest PTYs are gone.
        """
        manager = getattr(self, "desk_manager", None)
        if manager is not None:
            try:
                manager.shutdown_sync()
            except Exception as exc:
                logger.debug("sync display teardown failed: %s", exc)
        try:
            self.session_manager.close_all()
        except Exception as exc:
            logger.debug("sync shell teardown failed: %s", exc)

    async def exit_app(self) -> None:
        await self.shutdown(terminate=True)

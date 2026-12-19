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
        """Open a new shell on the container (in-flight guard against double-tap)."""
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
        """Display environment (DISPLAY, PULSE_SERVER) for a new shell; empty with no display running."""
        manager = getattr(self, "desk_manager", None)
        if manager is None:
            return {}
        try:
            return manager.guest_display_env(container)
        except Exception as exc:
            logger.debug("display env lookup failed for %s: %s", container, exc)
            return {}

    def _shell_env_for(self, container: str) -> dict[str, str]:
        """Display env for a new shell; must win over stale user values."""
        return self._display_env_for(container)

    async def _open_session_impl(self, container: str) -> None:
        state.session_error = ""
        # An image ref passed instead of a container name resolves to the installed container.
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
        # Interstitial here is allowed (AdMob: terminal-adjacent breaks only, never mid-type).
        await self.ad_service.show_interstitial()

    async def open_session_with_options(self, container: str, opts: dict) -> None:
        """Open a new shell with the upstream login options."""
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
            # Never re-raise: an exception out of a page.run_task handler becomes a page-error storm in Flet.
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
        await self._update_fgs()  # stops only when no shells and no displays remain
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
        """Atexit teardown: synchronous only; scheduling asyncio here raises 'cannot schedule new futures'."""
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

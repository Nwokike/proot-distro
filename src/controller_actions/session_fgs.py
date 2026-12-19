"""The foreground service + notification lifecycle."""

from __future__ import annotations

import asyncio
import logging

from core.constants import (
    APP_NAME,
    NOTIFICATION_ACTION_EXIT,
    NOTIFICATION_ACTION_MIC,
    NOTIFICATION_ACTION_OPEN,
    NOTIFICATION_ACTION_WAKELOCK,
    NOTIFICATION_CHANNEL_SESSIONS,
    NOTIFICATION_CHANNEL_SESSIONS_NAME,
    NOTIFICATION_ID_FGS,
)
from core.state import state

logger = logging.getLogger(__name__)


class SessionFgsMixin:
    async def _ensure_notification_permission(self) -> bool:
        """Request POST_NOTIFICATIONS (Android 13+) before starting the FGS."""
        notifications = getattr(self, "notifications", None)
        if notifications is None:
            return False
        try:
            granted = await notifications.request_permissions()
            if not granted:
                logger.warning("Notification permission denied by user")
            return granted
        except Exception as exc:
            logger.debug("Notification permission request failed: %s", exc)
            return False

    def _fgs_serial(self) -> asyncio.Lock:
        lock = getattr(self, "_fgs_lock_obj", None)
        if lock is None:
            lock = asyncio.Lock()
            self._fgs_lock_obj = lock
        return lock

    async def _start_fgs(
        self,
        label: str,
        *,
        mic_available: bool = False,
        mic_on: bool = False,
        force: bool = False,
        payload: str | None = None,
        open_action: bool = False,
    ) -> None:
        async with self._fgs_serial():
            await self._start_fgs_locked(
                label,
                mic_available=mic_available,
                mic_on=mic_on,
                force=force,
                payload=payload,
                open_action=open_action,
            )

    async def _start_fgs_locked(
        self,
        label: str,
        *,
        mic_available: bool = False,
        mic_on: bool = False,
        force: bool = False,
        payload: str | None = None,
        open_action: bool = False,
    ) -> None:
        """Start the foreground service notification that keeps sessions alive in the background."""
        notifications = getattr(self, "notifications", None)
        if notifications is None:
            return
        mic_state = (mic_available, mic_on)
        active = getattr(self, "_fgs_active", None)
        if (
            active is True
            and not force
            and getattr(self, "_fgs_label", "") == label
            and getattr(self, "_fgs_mic_state", None) == mic_state
            and getattr(self, "_fgs_payload", None) == payload
            and getattr(self, "_fgs_open_action", None) == open_action
            and getattr(self, "_fgs_wakelock", None) == state.manual_wakelock
        ):
            return
        try:
            from flet_notifications import (
                AndroidForegroundServiceType,
                AndroidServiceStartType,
                NotificationAction,
            )

            await self._ensure_notification_permission()
            actions = []
            if open_action:
                actions.append(NotificationAction(id=NOTIFICATION_ACTION_OPEN, title="Open"))
            if mic_available:
                actions.append(
                    NotificationAction(
                        id=NOTIFICATION_ACTION_MIC,
                        title="Microphone on" if mic_on else "Microphone off",
                    )
                )
            actions.append(
                NotificationAction(
                    id=NOTIFICATION_ACTION_WAKELOCK,
                    title="Allow sleep" if state.manual_wakelock else "Keep awake",
                )
            )
            actions.append(NotificationAction(id=NOTIFICATION_ACTION_EXIT, title="Exit"))
            await notifications.start_foreground_service(
                id=NOTIFICATION_ID_FGS,
                title=APP_NAME,
                body=label,
                payload=payload,
                start_type=AndroidServiceStartType.STICKY,
                service_types=[AndroidForegroundServiceType.SPECIAL_USE],
                actions=actions,
                options=self._session_notification_options(),
            )
            self._fgs_active = True
            self._fgs_label = label
            self._fgs_mic_state = mic_state
            self._fgs_payload = payload
            self._fgs_open_action = open_action
            self._fgs_wakelock = state.manual_wakelock
            logger.info("FGS started (%s)", label)
        except Exception as exc:
            logger.warning("FGS start failed: %s", exc)

    @staticmethod
    def _session_notification_options():
        """Session notification options: LOW-importance channel so label changes never sound."""
        try:
            import flet_notifications as ftn

            return ftn.AndroidOptions(
                channel=ftn.NotificationChannel(
                    id=NOTIFICATION_CHANNEL_SESSIONS,
                    name=NOTIFICATION_CHANNEL_SESSIONS_NAME,
                    importance=ftn.AndroidImportance.LOW,
                ),
                silent=True,
                only_alert_once=True,
            )
        except Exception:
            return None

    def _mic_target(self):
        """The display the notification targets: focused, else the most recent running/starting display."""
        manager = getattr(self, "desk_manager", None)
        if manager is None:
            return None
        candidates = manager.running() + manager.starting()
        if not candidates:
            return None
        from core.state import state

        for session in candidates:
            if session.key == state.active_display:
                return session
        return candidates[-1]

    async def _update_fgs(self, force: bool = False) -> None:
        """Ref-count the FGS: runs while any shell, display or install job is alive; STARTING/STOPPING sessions count too."""
        if getattr(self, "_shutting_down", False):
            return
        shells = list(getattr(self.session_manager, "entries", {}) or {})
        displays = []
        manager = getattr(self, "desk_manager", None)
        if manager is not None:
            displays = manager.starting() + manager.visible()
        jobs = []
        store = getattr(self, "install_jobs", None)
        if store is not None:
            try:
                jobs = store.active()
            except Exception as exc:
                logger.debug("install job read failed: %s", exc)
        if displays:
            names = ", ".join(sorted(s.key for s in displays))
            label = (
                f"Display running: {names}"
                if len(displays) == 1
                else f"{len(displays)} displays running: {names}"
            )
            mic_session = self._mic_target()
            await self._start_fgs(
                label,
                mic_available=True,
                mic_on=bool(mic_session is not None and mic_session.mic),
                force=force,
                payload=f"display:{mic_session.key}" if mic_session is not None else None,
                open_action=True,
            )
        elif shells:
            names = ", ".join(sorted(shells))
            label = (
                f"Linux session running: {names}"
                if len(shells) == 1
                else f"{len(shells)} Linux sessions running: {names}"
            )
            await self._start_fgs(label, force=force, payload=f"shell:{sorted(shells)[-1]}")
        elif jobs:
            titles = sorted({job.title or job.target for job in jobs})
            names = ", ".join(titles)
            label = (
                f"Installing {names}"
                if len(titles) == 1
                else f"{len(titles)} installs running: {names}"
            )
            await self._start_fgs(label, force=force)
        else:
            await self._stop_fgs()

    async def _stop_fgs(self) -> None:
        async with self._fgs_serial():
            await self._stop_fgs_locked()

    async def _stop_fgs_locked(self) -> None:
        notifications = getattr(self, "notifications", None)
        if notifications is None:
            return
        # None = unknown (fresh controller after a warm reopen): still attempt to stop.
        if getattr(self, "_fgs_active", None) is False:
            return
        try:
            await notifications.stop_foreground_service()
            self._fgs_active = False
            self._fgs_label = ""
            self._fgs_payload = None
            self._fgs_open_action = False
            self._fgs_mic_state = None
            logger.info("FGS stopped")
        except Exception as exc:
            logger.debug("FGS stop failed: %s", exc)

    async def open_notification_settings(self) -> None:
        """Open system notification settings when notifications are off, else report they are enabled."""
        notifications = getattr(self, "notifications", None)
        if notifications is None:
            return
        try:
            enabled = await notifications.are_notifications_enabled()
            state.notifications_enabled = bool(enabled)
            if enabled:
                self.show_snack("notifications are enabled")
            else:
                await notifications.open_settings()
        except Exception as exc:
            logger.debug("notification settings unavailable: %s", exc)

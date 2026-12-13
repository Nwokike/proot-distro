"""Distro management actions: install, remove, reset, search, cache."""

from __future__ import annotations

import asyncio
import logging
import secrets

import flet as ft

from core import theme, tokens
from core.constants import SEARCH_LIMIT_DEFAULT
from core.state import state

from ._common import _reason

logger = logging.getLogger(__name__)


class DistroActions:
    @staticmethod
    def _derive_container_name(image_ref: str) -> str:
        """Derive a valid container name from an image ref — mirrors upstream
        proot_distro.helpers.docker.refs.derive_alias: take the last path
        component after '/', strip the tag. 'archlinux/archlinux' -> 'archlinux'."""
        repo = image_ref.strip().split("@")[0].split(":")[0]
        return repo.rsplit("/", 1)[-1]

    async def install_distro(
        self,
        image: str,
        name: str,
        arch: str = "",
        insecure: bool = False,
        username: str = "",
    ) -> None:
        if state.installing:
            return
        if not state.online:
            self.show_snack("you're offline. Connect to a network to install")
            return
        await self._warn_low_battery()
        if await asyncio.to_thread(self.proot.busy_locks):
            state.busy_note = "another install is already running"
            return
        # Sanitize: a container name must never contain '/' (upstream
        # require_valid_name rejects it). Derive from the image ref if the
        # user left the name blank or typed an invalid one.
        if not name.strip() or "/" in name:
            name = self._derive_container_name(image)
        state.installing = name or image
        state.install_stage = "preparing"
        state.install_logs = []
        state.install_completed = False
        state.install_dialog_minimized = False
        state.busy_note = ""

        loop = self.page.loop

        def _apply_line(line: str) -> None:
            clean = line.strip()
            # Assign new list objects for every line: the rows previously
            # mutated `state.install_logs` in place, which does not notify
            # `@ft.observable` and therefore did not reliably repaint the
            # progress dialog/banner.
            state.install_stage = clean
            if clean:
                state.install_logs = [*state.install_logs[-tokens.INSTALL_LOG_MAX_LINES :], clean]
            # Live-update the modal controls if the dialog is still open.
            stage_ctrl = getattr(self.page, "_install_stage_text", None)
            logs_ctrl = getattr(self.page, "_install_logs_column", None)
            if stage_ctrl is not None:
                stage_ctrl.value = clean or state.install_stage
                stage_ctrl.update()
            from core import tokens as _t

            if logs_ctrl is not None:
                # Incremental append: rebuilding 60 Text controls per line was
                # O(n) control churn on every install chunk.
                logs_ctrl.controls.append(
                    ft.Text(
                        clean,
                        font_family=_t.MONO_FONT,
                        size=_t.FONT_XXS,
                        color=theme.text_dim(),
                    )
                )
                if len(logs_ctrl.controls) > 60:
                    del logs_ctrl.controls[: len(logs_ctrl.controls) - 60]
                logs_ctrl.update()
            dialog = getattr(self.page, "_install_dialog", None)
            if dialog is not None and getattr(dialog, "open", False):
                try:
                    dialog.update()
                except RuntimeError:
                    pass

        def _on_line(line: str) -> None:
            loop.call_soon_threadsafe(_apply_line, line)

        def _run():
            return self.proot.install(
                image,
                name,
                on_line=_on_line,
                override_arch=arch or None,
                allow_insecure=insecure,
            )

        outcome = None
        try:
            outcome = await asyncio.to_thread(_run)
            if outcome.ok:
                state.install_stage = f"installed {state.installing}"
                self._remember_install(state.installing or name, image, arch, insecure)
                container = state.installing or name
                state.install_stage = f"installed {container}; creating the Linux user"
                created = await self.create_linux_user(container, username)
                if not created.get("ok"):
                    state.install_stage = (
                        f"installed {container}; the Linux user was not created: "
                        f"{created.get('reason') or 'unknown error'}"
                    )
            else:
                state.install_stage = (
                    self.proot.PULL_LIMIT_COPY
                    if self.proot.is_pull_limit(outcome)
                    else self.proot.friendly_job_error(outcome)
                )
                self.show_snack(state.install_stage)
        except Exception as exc:
            state.install_stage = f"install failed: {exc!r}"
            self.show_snack(state.install_stage)
            logger.exception("Could not install %s", image)
            raise
        finally:
            installed_now = state.installing
            state.installing = None
            await self.refresh_containers()
            # Close the install progress modal automatically when done, unless
            # the user already minimized it into the background banner.
            if not state.install_dialog_minimized:
                self.page.pop_dialog()
            dialog = getattr(self.page, "_install_dialog", None)
            if dialog is not None and not dialog.open:
                self.page._install_dialog = None
                self.page._install_stage_text = None
                self.page._install_logs_column = None
            if installed_now and outcome is not None and outcome.ok:
                from core import shared_services

                state.install_completed = True
                self.page.run_task(
                    shared_services.announce, f"{name or image} installed", self.page
                )
                state.last_installed = installed_now
                await self.ad_service.show_interstitial()

    @staticmethod
    def _remember_install(container: str, image: str, arch: str | None, insecure: bool) -> None:
        """Record how the container was installed. Reset must reproduce the
        SAME install — upstream's reset re-pulls with TLS verification and
        cannot carry --allow-insecure (device audit 2026-11-14)."""
        import json

        from core import storage_paths

        meta = storage_paths.containers_dir() / container / "app-install.json"
        try:
            meta.write_text(
                json.dumps({"image": image, "arch": arch or "", "insecure": bool(insecure)}),
                encoding="utf-8",
            )
        except OSError as exc:
            logger.debug("install metadata not written for %s: %r", container, exc)

    @staticmethod
    def _install_metadata(container: str) -> dict:
        import json

        from core import storage_paths

        meta = storage_paths.containers_dir() / container / "app-install.json"
        try:
            data = json.loads(meta.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    async def _stop_container_sessions(self, name: str) -> None:
        """Stop this container's displays/shells before touching its rootfs."""
        manager = getattr(self, "desk_manager", None)
        if manager is not None:
            for session in list(manager.for_container(name)):
                try:
                    await manager.stop(session.key)
                except Exception as exc:
                    logger.debug("display stop before container op failed: %s", exc)
                if state.active_display == session.key:
                    state.active_display = None
        entries = [
            entry
            for entry in list((getattr(self.session_manager, "entries", {}) or {}).values())
            if getattr(entry, "container", "") == name
        ]
        for entry in entries:
            try:
                await asyncio.to_thread(self.session_manager.close, entry.key)
            except Exception as exc:
                logger.debug("shell stop before container op failed: %s", exc)
            if state.active_session == entry.key:
                state.active_session = None

    async def _drop_unshared_image(self, removed: str, meta: dict) -> None:
        """After Remove, delete the cached image if no other container uses it.

        Legacy containers may have no app-install.json; if any other container's
        image is unknown, keep the cache rather than risk deleting a shared
        image it still needs for reset/reinstall.
        """
        image = str(meta.get("image") or "").strip()
        if not image:
            return
        for row in state.containers or []:
            other = str(row.get("name") or "")
            if not other or other == removed:
                continue
            other_image = str(self._install_metadata(other).get("image") or "")
            if not other_image or other_image == image:
                return
        try:
            await asyncio.to_thread(
                self.proot.remove_cached_image,
                image,
                override_arch=str(meta.get("arch") or "") or None,
            )
        except Exception as exc:
            logger.debug("cached image cleanup for %s failed: %s", image, exc)

    async def _forget_container_data(self, name: str) -> None:
        """Manual presets and per-container selections for a removed Linux."""
        import json

        from core import probe_cache
        from core.constants import PREF_APP_PRESETS, PREF_DESKTOP_SELECTION

        presets = [
            item for item in (state.app_presets or []) if str(item.get("container") or "") != name
        ]
        if len(presets) != len(state.app_presets or []):
            state.app_presets = presets
            prefs = getattr(self, "prefs", None)
            if prefs is not None:
                try:
                    await prefs.set(PREF_APP_PRESETS, json.dumps(presets))
                except Exception as exc:
                    logger.debug("app preset cleanup failed: %s", exc)
        detected = dict(state.detected_apps or {})
        detected.pop(name, None)
        state.detected_apps = detected
        stamps = dict(state.detected_apps_at or {})
        stamps.pop(name, None)
        state.detected_apps_at = stamps
        probe_cache.drop("apps", name)
        selection = dict(state.desktop_selection or {})
        selection.pop(name, None)
        state.desktop_selection = selection
        prefs = getattr(self, "prefs", None)
        if prefs is not None:
            try:
                await prefs.set(PREF_DESKTOP_SELECTION, json.dumps(selection))
            except Exception as exc:
                logger.debug("desktop selection cleanup failed: %s", exc)

    async def remove_container(self, name: str) -> None:
        meta = self._install_metadata(name)
        await self._stop_container_sessions(name)
        outcome = await asyncio.to_thread(self.proot.remove_container, name)
        self.show_snack(f"removed {name}" if outcome.ok else self.proot.friendly_job_error(outcome))
        if outcome.ok:
            from controller_actions.display_actions import invalidate_display_support

            invalidate_display_support(name)
            await self.forget_container_user(name)
            await self._forget_container_data(name)
            await self._drop_unshared_image(name, meta)
        await self.refresh_containers()
        if outcome.ok:
            await self.ad_service.show_interstitial()

    async def _reset_insecure(self, name: str, meta: dict):
        """Reset an insecure-registry container without losing it on failure.

        Upstream reset re-pulls with TLS verification and cannot carry
        --allow-insecure, so the app replays its own install. The old rootfs
        is renamed to a temporary backup first and restored if the install
        fails; it is deleted only after the replacement succeeds."""
        image = str(meta["image"])
        arch = str(meta.get("arch") or "") or None
        backup = f"{name}-reset-{secrets.token_hex(3)}"
        renamed = await asyncio.to_thread(self.proot.rename_container, name, backup)
        if not renamed.ok:
            return renamed
        try:
            outcome = await asyncio.to_thread(
                self.proot.install,
                image,
                name,
                override_arch=arch,
                allow_insecure=True,
            )
        except Exception as exc:
            from services.proot_service import Outcome

            await asyncio.to_thread(self.proot.remove_container, name)
            restored = await asyncio.to_thread(self.proot.rename_container, backup, name)
            if not restored.ok:
                self.show_snack(
                    f"reset failed; the original {name} is preserved as {backup} "
                    f"({self.proot.friendly_job_error(restored)})"
                )
            return Outcome(False, f"reset failed: {exc}")
        if outcome.ok:
            await asyncio.to_thread(self.proot.remove_container, backup)
            # Keep the metadata: a SECOND reset must stay on this path.
            self._remember_install(name, image, arch or "", True)
            return outcome
        # Failure: discard the partial replacement and restore the original.
        await asyncio.to_thread(self.proot.remove_container, name)
        restored = await asyncio.to_thread(self.proot.rename_container, backup, name)
        if not restored.ok:
            self.show_snack(
                f"reset failed; the original {name} is preserved as {backup} "
                f"({self.proot.friendly_job_error(restored)})"
            )
        return outcome

    async def reset_container(self, name: str) -> None:
        meta = self._install_metadata(name)
        await self._stop_container_sessions(name)
        if meta.get("insecure") and meta.get("image"):
            outcome = await self._reset_insecure(name, meta)
        else:
            outcome = await asyncio.to_thread(self.proot.reset_container, name)
        self.show_snack(f"reset {name}" if outcome.ok else self.proot.friendly_job_error(outcome))
        if outcome.ok:
            # The rootfs changed on disk — drop the cached caps and re-probe.
            from controller_actions.display_actions import invalidate_display_support
            from services import user_service

            invalidate_display_support(name)
            # Reset installs a fresh image, so the recorded Linux user and its
            # home are gone. Recreate it instead of leaving the card pointing
            # at a user that no longer exists.
            selected = user_service.container_default(name)
            if selected and selected != "root" and not user_service.user_exists(name, selected):
                created = await self.create_linux_user(name, selected)
                if not created.get("ok"):
                    self.show_snack(
                        f"reset {name}; the Linux user was not recreated: "
                        f"{created.get('reason') or 'unknown error'}"
                    )
            await self.probe_display(name)
        await self.refresh_containers()
        if outcome.ok:
            await self.ad_service.show_interstitial()

    async def search_distro(self, query: str, limit: int = SEARCH_LIMIT_DEFAULT) -> None:
        if not state.online:
            state.search_status = "offline — connect to search Docker Hub"
            return
        state.search_status = f"searching “{query}”…"
        try:
            results = await asyncio.to_thread(self.proot.search_images, query, limit)
        except Exception as exc:
            state.search_results = []
            state.search_status = f"search failed: {_reason(exc)}"
            logger.exception("Distro search failed for %r", query)
            raise
        state.search_results = results
        state.search_status = (
            f"{len(results)} result(s). Tap one to fill the fields"
            if results
            else "no results (or the search failed)"
        )

    async def clear_cache(self) -> None:
        if state.cache_busy:
            return
        await self.ad_service.show_interstitial()
        state.cache_busy = True
        try:
            outcome = await asyncio.to_thread(self.proot.clear_cache)
            self.show_snack(
                "cached downloads cleared" if outcome.ok else self.proot.friendly_job_error(outcome)
            )
        except Exception as exc:
            self.show_snack(f"cache clear failed: {exc!r}")
            logger.exception("Could not clear the image cache")
            raise
        finally:
            state.cache_busy = False
            await self.refresh_containers()

    async def clear_app_cache(self) -> None:
        """Clear the app's own regenerable caches: probe results and temp.

        Distinct from 'Clear all cache', which drops OCI layers. Nothing here
        is durable: probe entries rebuild on the next mount, temp is throwaway
        (`.flet/README.md`), and display logs live in the data root untouched."""
        from core import probe_cache, storage_paths
        from services import proot_service

        try:
            probes = await asyncio.to_thread(probe_cache.drop_all)
            temp_files = await asyncio.to_thread(storage_paths.sweep_temp, 0)
            await asyncio.to_thread(proot_service.clear_icon_index)
        except Exception as exc:
            self.show_snack(f"app cache clear failed: {exc!r}")
            logger.exception("Could not clear the app cache")
            return
        state.display_support = {}
        state.detected_apps = {}
        self.show_snack(f"app cache cleared ({probes} probe(s), {temp_files} temp file(s))")

    async def clear_orphan_layers(self) -> None:
        if state.cache_busy:
            return
        await self.ad_service.show_interstitial()
        state.cache_busy = True
        try:
            outcome = await asyncio.to_thread(self.proot.clear_cache, orphan=True)
            self.show_snack(
                "orphan layers cleared" if outcome.ok else self.proot.friendly_job_error(outcome)
            )
        except Exception as exc:
            self.show_snack(f"orphan sweep failed: {exc!r}")
            logger.exception("Could not sweep orphan image layers")
            raise
        finally:
            state.cache_busy = False
            await self.refresh_containers()

    async def remove_cached_image(self, identifier: str) -> None:
        if state.cache_busy:
            return
        await self.ad_service.show_interstitial()
        state.cache_busy = True
        try:
            outcome = await asyncio.to_thread(self.proot.remove_cached_image, identifier)
            self.show_snack(
                f"removed {identifier}" if outcome.ok else self.proot.friendly_job_error(outcome)
            )
        except Exception as exc:
            self.show_snack(f"image remove failed: {exc!r}")
            logger.exception("Could not remove cached image %s", identifier)
            raise
        finally:
            state.cache_busy = False
            await self.refresh_containers()

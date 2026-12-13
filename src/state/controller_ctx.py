"""Controller bridge — AppController populates, views read via context.

No-op defaults mean a view can always call a method during the first render;
AppController fills the real implementations before `page.render`.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

import flet as ft


def _noop(*_args, **_kwargs) -> None:
    # Absorbs any arity: defaults are called with the real methods' signatures.
    return None


async def _noop_async(*_args, **_kwargs) -> None:
    return None


@dataclass
class ControllerMethods:
    # Distro manager
    refresh_containers: Callable[[], Awaitable[None]] = _noop_async
    install_distro: Callable[..., Awaitable[None]] = field(default=_noop_async)
    create_linux_user: Callable[..., Awaitable[None]] = field(default=_noop_async)
    repair_linux_user: Callable[..., Awaitable[None]] = field(default=_noop_async)
    set_container_user: Callable[..., Awaitable[None]] = field(default=_noop_async)
    set_linux_password: Callable[..., Awaitable[None]] = field(default=_noop_async)
    set_default_username: Callable[..., Awaitable[None]] = field(default=_noop_async)
    remove_container: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    reset_container: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    search_distro: Callable[[str, int], Awaitable[None]] = field(default=_noop_async)
    open_notification_settings: Callable[[], Awaitable[None]] = field(default=_noop_async)
    open_developer_tools: Callable[..., Awaitable[None]] = field(default=_noop_async)
    save_display_settings: Callable[[], Awaitable[None]] = field(default=_noop_async)
    save_terminal_settings: Callable[[], Awaitable[None]] = field(default=_noop_async)
    check_updates_now: Callable[[], Awaitable[None]] = field(default=_noop_async)
    replay_onboarding: Callable[[], Awaitable[None]] = field(default=_noop_async)
    save_env_defaults: Callable[..., Awaitable[None]] = field(default=_noop_async)
    save_app_preset: Callable[..., Awaitable[None]] = field(default=_noop_async)
    delete_app_preset: Callable[..., Awaitable[None]] = field(default=_noop_async)
    open_settings_section: Callable[..., Awaitable[None]] = field(default=_noop_async)
    # One-shot command inside a container (Entrypoint/Cmd + args), PTY-captured
    run_container: Callable[[str, str], Awaitable[None]] = field(default=_noop_async)

    # Settings
    clear_cache: Callable[[], Awaitable[None]] = field(default=_noop_async)
    clear_app_cache: Callable[[], Awaitable[None]] = field(default=_noop_async)
    clear_orphan_layers: Callable[[], Awaitable[None]] = field(default=_noop_async)
    clear_build_cache: Callable[[], Awaitable[None]] = field(default=_noop_async)
    remove_cached_image: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    storage_detail: Callable[[], Awaitable[dict]] = field(default=_noop_async)
    refresh_storage_detail: Callable[[], Awaitable[None]] = field(default=_noop_async)
    set_docker_token: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    set_theme_mode: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    cycle_theme_mode: Callable[[], Awaitable[None]] = field(default=_noop_async)
    check_probe: Callable[[], Awaitable[None]] = field(default=_noop_async)
    show_privacy_options: Callable[[], Awaitable[None]] = field(default=_noop_async)

    # Shell-level
    show_snack: Callable[[str], None] = field(default=_noop)

    # Container actions
    rename_container: Callable[[str, str], Awaitable[None]] = field(default=_noop_async)
    backup_container: Callable[[str, str | None, str | None], Awaitable[None]] = field(
        default=_noop_async
    )
    restore_container: Callable[[], Awaitable[None]] = field(default=_noop_async)
    copy_path: Callable[[str, str, bool, bool], Awaitable[None]] = field(default=_noop_async)
    sync_path: Callable[[str, str, bool, bool], Awaitable[None]] = field(default=_noop_async)
    inspect_container: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    list_sessions: Callable[[], Awaitable[None]] = field(default=_noop_async)
    kill_session: Callable[[str, str | None], Awaitable[None]] = field(default=_noop_async)
    kill_all_sessions: Callable[[str | None], Awaitable[None]] = field(default=_noop_async)

    # Onboarding + hints
    finish_onboarding: Callable[[], Awaitable[None]] = field(default=_noop_async)

    # Terminal sessions
    open_session: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    open_session_with_options: Callable[[str, dict], Awaitable[None]] = field(default=_noop_async)
    leave_session: Callable[[], Awaitable[None]] = field(default=_noop_async)
    close_session: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    exit_app: Callable[[], Awaitable[None]] = field(default=_noop_async)

    # Display / X11 sessions — methods take the session key "container:display"
    # (start_display takes the container and picks a display number).
    open_display: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    open_desktop: Callable[..., Awaitable[None]] = field(default=_noop_async)
    open_desktop_install: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    install_desktop: Callable[..., Awaitable[None]] = field(default=_noop_async)
    save_desktop_recipe: Callable[..., Awaitable[str]] = field(default=_noop_async)
    delete_desktop_recipe: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    register_desktop: Callable[..., Awaitable[None]] = field(default=_noop_async)
    pin_shortcut: Callable[..., Awaitable[None]] = field(default=_noop_async)
    probe_display: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    probe_apps: Callable[[str, bool], Awaitable[None]] = field(default=_noop_async)
    start_display: Callable[[str, str | None, int | None, dict | None, bool], Awaitable[None]] = (
        field(default=_noop_async)
    )
    stop_display: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    set_display_mic: Callable[[str, bool], Awaitable[None]] = field(default=_noop_async)
    start_x_display: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    retry_display: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    resume_display: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    show_display_logs: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    open_x11_settings: Callable[[str | None], Awaitable[None]] = field(default=_noop_async)
    toggle_display_option: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    estimate_desktop_size: Callable[..., Awaitable[dict | None]] = field(default=_noop_async)
    cancel_job: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    dismiss_job: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    show_job: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    retry_job: Callable[[str], Awaitable[None]] = field(default=_noop_async)
    open_job_desktop: Callable[[str], Awaitable[None]] = field(default=_noop_async)

    # Build / push (Dockerfile → OCI image → registry)
    run_build: Callable[[dict], Awaitable[None]] = field(default=_noop_async)
    push_image: Callable[[str, str, bool], Awaitable[None]] = field(default=_noop_async)


ControllerMethodsCtx = ft.create_context(ControllerMethods())

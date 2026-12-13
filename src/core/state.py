"""Observable app state."""

from __future__ import annotations

import flet as ft

DEFAULT_DISPLAY_SETTINGS: dict = {
    "_display_settings_version": 2,
    "audio_rate": 0,
    "audio_no_close_hack": False,
    "mic_rate": 0,
    "mic_format": "",
    "mic_channels": 0,
    "resample_method": "",
    "audio_latency_ms": 0,
    "audio_pm": 2,
    "mic": True,  # ON when a display starts; notification/Running row can turn it off
    "forward_guest_notifications": True,
    # A single app has no desktop WM; fill the window instead of leaving it small.
    "fill_screen": True,
}


def _is_online(types) -> bool:
    """True unless every reported connectivity type is none."""
    if not types:
        return True
    return any(getattr(item, "value", item) not in ("none", "None") for item in types)


def merge_display_settings(loaded: dict) -> dict:
    """Defaults + saved values, repairing the 1.3.0 test build's mic default."""
    try:
        version = int(loaded.get("_display_settings_version", 0) or 0)
    except (TypeError, ValueError):
        version = 0
    if version < 2:
        # The old build persisted mic=False and had no start-time switch; a
        # runtime toggle never wrote to this store.
        loaded["mic"] = True
        loaded["_display_settings_version"] = 2
    return {**DEFAULT_DISPLAY_SETTINGS, **loaded}


DEFAULT_TERMINAL_SETTINGS: dict = {
    "theme": "",  # empty follows the app mode
    "font_size": 0.0,
    "cursor_blink": True,
}


@ft.observable
class AppState:
    probe_passed: bool = False
    probe_summary: str = ""
    data_note: str = ""

    containers: list = None
    installing: str | None = None
    install_stage: str = ""
    install_logs: list = None
    install_completed: bool = False
    last_installed: str = ""
    install_dialog_minimized: bool = False
    busy_note: str = ""
    search_status: str = ""
    search_results: list = None

    storage_bytes: int = 0
    cached_count: int = 0
    cached_images: list = None
    storage_detail: dict | None = None
    cache_busy: bool = False
    online: bool = True
    settings_section: str = ""
    env_defaults: dict = None
    env_removed: list = None
    sandbox_revision: int = 0
    manual_wakelock: bool = False
    direct_launch: bool = False
    default_username: str = ""
    container_users: dict = None
    storage_containers_bytes: int = 0
    storage_cache_bytes: int = 0
    notifications_enabled: bool | None = None
    running_sessions: list | None = None
    terminal_settings: dict = None
    terminal_theme_rev: int = 0
    device_orientation: str = "portrait"
    keyboard_inset: float = 0.0
    docker_token: str = ""
    theme_mode: str = "system"
    theme_revision: int = 0
    terminal_fullscreen: bool = False

    run_busy: str | None = None
    run_status: str = ""
    run_output: str = ""

    build_busy: bool = False
    build_stage: str = ""
    build_logs: list = None
    build_result: dict | None = None
    push_busy: bool = False
    push_status: str = ""

    app_ready: bool = False
    startup_stage: str = ""
    onboarding_done: bool = False
    can_request_ads: bool = False

    update_available: bool = False
    update_data: dict | None = None

    active_session: str | None = None
    session_error: str = ""

    active_display: str | None = None
    detected_apps: dict | None = None
    detected_apps_at: dict | None = None
    app_presets: list | None = None
    desktop_recipes: list | None = None
    desktop_selection: dict | None = None
    jobs: list | None = None
    jobs_rev: int = 0
    # Session/log revisions let the Display tab re-read without a tab switch.
    display_sessions_rev: int = 0
    display_log_rev: int = 0
    display_status: str = "idle"
    display_status_text: str = ""
    display_error: str = ""
    display_support: dict | None = None
    # App-side audio/mic options; rendering settings live in the X11 window.
    display_settings: dict | None = None

    def __init__(self):
        self.containers = []
        self.search_results = []
        self.cached_images = []
        self.install_logs = []
        self.build_logs = []
        self.display_support = {}
        self.display_settings = dict(DEFAULT_DISPLAY_SETTINGS)
        self.desktop_recipes = []
        self.desktop_selection = {}
        self.jobs = []


state = AppState()

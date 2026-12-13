"""Regression contracts for the tester's 2026-12-09 feedback."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _source(path: str) -> str:
    return (ROOT / "src" / path).read_text(encoding="utf-8")


def test_closing_the_native_window_detaches_instead_of_stopping():
    spawn = _source("services/desk_service/spawn_mixin.py")
    assert "_watch_closed_marker" not in spawn
    assert "The X button finishes the Activity; that closes the whole display" not in spawn
    session = _source("controller_actions/display_session.py")
    assert "consume_closed_marker(session.tag)" in session


def test_files_modal_has_only_the_title_x():
    modal = _source("screens/files/modal.py")
    assert "CLOSE_ROUNDED" in modal
    assert 'ft.TextButton(\n                        "Close"' not in modal
    assert 'ft.TextButton("Close"' not in modal


def test_display_banner_detaches_the_shell_before_switching_tabs():
    shell = _source("app_shell.py")
    assert "state.active_session = None" in shell
    assert "on_click=_show_displays" in shell


def test_apps_show_150_first_and_merge_background_scans():
    view = _source("screens/display_view.py")
    assert "ft.use_state(150)" in view
    apps = _source("controller_actions/display_apps.py")
    assert "previous = list(detected.get(container) or [])" in apps
    assert "by_cmd" in apps
    section = _source("screens/display_apps_section.py")
    assert "visible_count + 100" in section


def test_multiple_desktops_can_be_chosen_from_the_card():
    card = _source("screens/container_card.py")
    assert "Choose desktop…" in card
    assert "methods.open_desktop, cname, recipe.id" in card
    session = _source("controller_actions/display_session.py")
    assert "async def open_desktop(self, container: str, recipe_id" in session


def test_removing_a_container_forgets_manual_presets():
    actions = _source("controller_actions/distro_actions.py")
    assert "_forget_container_data" in actions
    assert "PREF_APP_PRESETS" in actions
    assert "await self._forget_container_data(name)" in actions


def test_shortcut_failure_surfaces_the_real_reason():
    service = _source("services/shortcut_service.py")
    controller = _source("controller_actions/display_apps.py")
    assert 'f"error: {str(exc)' in service
    assert 'logger.warning("shortcut pin failed' in service
    assert 'result.startswith("error:")' in controller
    assert "This Linux was removed" in controller


def test_atexit_teardown_never_schedules_asyncio_work():
    source = _source("controller_actions/session_open.py")
    section = source.split("def shutdown_sync")[1].split("async def exit_app")[0]
    assert "asyncio.run" not in section
    assert "manager.shutdown_sync()" in section
    assert "session_manager.close_all()" in section


def test_home_offers_manjaro_leap_and_void_with_stable_names():
    home = _source("screens/distro/__init__.py")
    assert '"manjarolinux/base", "manjaro"' in home
    assert '"opensuse/leap", "leap"' in home
    assert '"ghcr.io/void-linux/void-glibc", "void-glibc"' in home
    assert '"ghcr.io/void-linux/void-musl", "void-musl"' in home


def test_ubuntu_is_the_last_home_tile_and_stays_installable():
    home = _source("screens/distro/__init__.py")
    assert '("Ubuntu", "ubuntu")' in home
    # Owner ruling: Ubuntu is the final tile, after Debian.
    assert home.index('("Debian", "debian")') < home.index('("Ubuntu", "ubuntu")')
    # An arbitrary image reference still goes through the same install path.
    actions = _source("controller_actions/distro_actions.py")
    assert "def install_distro" in actions and "derive_container_name" in actions


def test_developer_contact_is_the_owner_address():
    from core.constants import CONTACT_EMAIL

    assert CONTACT_EMAIL == "onyeka@kiri.ng"
    settings = _source("screens/settings/sections.py")
    assert "CONTACT_EMAIL" in settings


def test_desktop_chooser_auto_calculates_the_real_size():
    sheet = _source("components/desktop_install.py")
    assert "def _auto_size" in sheet
    assert "calculating exact size" in sheet
    assert "shared packages are reused" in sheet
    assert "exact for this container" in sheet


def test_cache_cleanup_never_deletes_an_image_with_unknown_ownership():
    import asyncio

    from controller_actions.distro_actions import DistroActions
    from core.state import state

    class Proot:
        def __init__(self):
            self.calls = []

        def remove_cached_image(self, *args, **kwargs):
            self.calls.append((args, kwargs))

    class Ctl(DistroActions):
        def __init__(self, metadata):
            self.proot = Proot()
            self.metadata = metadata

        def _install_metadata(self, name):
            return dict(self.metadata.get(name, {}))

    state.containers = [{"name": "debian"}, {"name": "legacy"}]
    ctl = Ctl({"legacy": {}})  # no image metadata
    try:
        asyncio.run(ctl._drop_unshared_image("debian", {"image": "debian:13", "arch": "aarch64"}))
        assert ctl.proot.calls == []  # unknown ownership: keep the cache
        ctl.metadata["legacy"] = {"image": "alpine:3.24"}
        asyncio.run(ctl._drop_unshared_image("debian", {"image": "debian:13", "arch": "aarch64"}))
        assert len(ctl.proot.calls) == 1
    finally:
        state.containers = []


def test_remove_stops_sessions_and_drops_the_unshared_image():
    actions = _source("controller_actions/distro_actions.py")
    assert "_stop_container_sessions" in actions
    assert "_drop_unshared_image" in actions
    assert "remove_cached_image" in actions

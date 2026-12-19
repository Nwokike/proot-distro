"""2.1.0 user-facing contracts: direct shortcuts, power, Void."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _src(path: str) -> str:
    return (ROOT / "src" / path).read_text(encoding="utf-8")


def test_shortcuts_open_the_shell_and_close_the_app_after_a_display():
    service = _src("services/shortcut_service.py")
    assert '"direct": True' in service
    assert "setDynamicShortcuts" in service
    assert "ArrayList" in service
    assert "getPackageName()" in service
    controller = _src("app_controller.py")
    assert "lambda: AppShell())" in controller
    assert "DirectLaunchView" not in controller
    assert "direct_launch" not in controller
    assert "direct_launch" not in _src("core/state.py")
    assert not (ROOT / "src" / "screens" / "direct_launch_view.py").exists()
    assert "finishAndRemoveTask" in service
    assert "_close_after_display" in _src("controller_actions/display_apps.py")
    session = _src("controller_actions/display_session.py")
    assert "_close_app_if_requested" in session


def test_wakelock_action_and_battery_permission_are_wired():
    fgs = _src("controller_actions/session_fgs.py")
    assert "NOTIFICATION_ACTION_WAKELOCK" in fgs
    assert "Keep awake" in fgs and "Allow sleep" in fgs
    project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "REQUEST_IGNORE_BATTERY_OPTIMIZATIONS" in project
    workflow = (ROOT / ".github/workflows/app.yml").read_text(encoding="utf-8")
    assert "REQUEST_IGNORE_BATTERY_OPTIMIZATIONS" in workflow


def test_void_presets_and_shell_repair_are_present():
    home = _src("screens/distro/__init__.py")
    assert "ghcr.io/void-linux/void-glibc" in home
    assert "ghcr.io/void-linux/void-musl" in home
    repairs = _src("services/desktop_repairs.py")
    assert "ensure_login_shell" in repairs
    argv = _src("services/session_service/argv.py")
    assert "_prepare_login_shell" in argv


def test_shell_selector_repairs_the_passwd_shell():
    options = _src("screens/container_dialogs/shell_options.py")
    assert "available_shells" in options
    assert '"shell"' in options
    users = _src("services/user_service.py")
    assert "set_login_shell" in users
    assert "usermod" in users


def test_container_card_carries_the_user_pill_and_install_has_no_typed_user():
    card = _src("screens/container_card.py")
    assert "pill_dropdown" in card
    assert "set_container_user" in card
    assert 'f"Create {name}"' in card
    assert "New Linux user…" in card
    assert "1000 <= uid < 60000" in card
    home = _src("screens/distro/__init__.py")
    assert "Linux user (optional)" not in home


def test_second_user_dialog_and_root_password_explanation():
    dialog = _src("screens/container_dialogs/linux_user.py")
    assert "is already created in" in dialog
    assert "not created in" in dialog
    assert "user_exists" in dialog and "create_linux_user" in dialog
    assert "Confirm password" in dialog
    root = _src("screens/container_dialogs/linux_password.py")
    assert "Root has no password to set" in root
    assert "ask_new_linux_user" in root
    menu = _src("screens/container_dialogs/menu.py")
    assert "New Linux user…" in menu and "repair_linux_user" in menu
    controller = _src("controller_actions/user_actions.py")
    assert "already exists in" in controller and "repair_linux_user" in controller
    # The install path calls create_linux_user with username="" and must use
    # the configured default instead of failing validation.
    assert "or user_service.container_default" in controller


def test_preset_order_puts_debian_second_and_fedora_before_void():
    home = _src("screens/distro/__init__.py")
    positions = {
        name: home.index(f'("{name}"')
        for name in (
            "Alpine",
            "Debian",
            "Fedora",
            "Void (glibc)",
            "Void (musl)",
            "Ubuntu",
        )
    }
    assert positions["Alpine"] < positions["Debian"]
    assert positions["Debian"] < positions["Fedora"]
    assert positions["Fedora"] < positions["Void (glibc)"]
    assert positions["Void (musl)"] < positions["Ubuntu"]

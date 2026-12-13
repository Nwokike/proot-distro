"""Non-root user defaults and the sudo bootstrap."""

from __future__ import annotations

from core.state import state
from services import proot_service, session_service, user_service


def test_username_normalization():
    assert user_service.normalize_username(" kiri ") == "kiri"
    assert user_service.normalize_username("Kiri") == ""
    assert user_service.normalize_username("bad name") == ""
    assert user_service.normalize_username("") == ""


def test_printed_login_command_keeps_shell_dollars():
    """proot-distro escapes $ for the printer; the app execs argv directly."""
    from proot_distro.session_quoting import dq

    from services.session_service.argv import _parse_proot_cmd_line

    script = 'USER_ID=1000\nUSER_ID=$((USER_ID + 1))\necho "$USER_ID"\n'
    # The exact shape of operations/session_prepare._format_command: every
    # argument is dq()-quoted and the line is folded with " \\\n  ".
    line = " \\\n  ".join(["env", "-i", *(dq(argument) for argument in ("/bin/sh", "-lc", script))])
    _env, argv = _parse_proot_cmd_line(line)

    assert argv == ["/bin/sh", "-lc", script]
    assert "\\$" not in argv[-1]


def test_bootstrap_has_a_no_tool_passwd_fallback():
    script = user_service._bootstrap_script("kiri", "/bin/sh")
    assert "USER_ID=1000" in script
    assert "/etc/passwd" in script and "/etc/shadow" in script
    assert "chown -R" in script


def test_resolve_user_prefers_explicit_then_container_then_global(monkeypatch):
    monkeypatch.setattr(
        proot_service, "container_users", lambda _c: [{"name": "kiri"}, {"name": "root"}]
    )
    state.default_username = "kiri"
    state.container_users = {"debian": "kiri"}

    assert user_service.resolve_user("debian") == "kiri"
    assert user_service.resolve_user("debian", "root") == "root"
    assert user_service.resolve_user("alpine") == "kiri"

    state.container_users = {"debian": "missing"}
    assert user_service.resolve_user("debian") == "kiri"


async def test_ensure_user_creates_and_reports_sudo(monkeypatch, tmp_path):
    root = tmp_path / "rootfs"
    (root / "bin").mkdir(parents=True)
    (root / "bin/sh").write_text("#!/bin/sh\n", encoding="utf-8")
    users: list[dict] = [{"name": "root"}]
    commands: list[list[str]] = []

    monkeypatch.setattr(proot_service, "container_rootfs", lambda _c: root)
    monkeypatch.setattr(proot_service, "container_users", lambda _c: list(users))

    def _capture(container, command, **_kwargs):
        commands.append(command)
        users.append({"name": "kiri"})
        return {"ok": True, "output": "PROOT_SUDO=1\nuid=1000(kiri)"}

    monkeypatch.setattr(session_service, "command_capture", _capture)

    result = await user_service.ensure_user("debian", "kiri")

    assert result["ok"] is True and result["created"] is True
    assert result["sudo"] is True
    assert users[-1]["name"] == "kiri"
    script = commands[0][-1]
    assert "NOPASSWD:ALL" in script
    assert "/bin/sh" in script
    # One file per user, and openSUSE's global targetpw is overridden so sudo
    # asks for this user's password, never root's.
    assert "/etc/sudoers.d/90-prootdistro-$USER_NAME" in script
    assert "Defaults:$USER_NAME !targetpw" in script
    assert "Defaults:$USER_NAME !rootpw" in script
    # Void's minimal image needs PAM config and a real shadow database.
    assert "pam-base" in script and "proot_ensure_shadow" in script
    assert 'grep -q "^$USER_NAME "' in script


async def test_root_can_receive_a_login_shell(monkeypatch, tmp_path):
    root = tmp_path / "rootfs"
    (root / "bin").mkdir(parents=True)
    (root / "bin/sh").write_text("#!/bin/sh\n", encoding="utf-8")
    monkeypatch.setattr(proot_service, "container_rootfs", lambda _c: root)
    monkeypatch.setattr(proot_service, "container_users", lambda _c: [{"name": "root"}])
    monkeypatch.setattr(
        session_service,
        "command_capture",
        lambda *_a, **_k: {"ok": True, "output": ""},
    )

    assert (await user_service.set_login_shell("debian", "root", "/bin/sh"))["ok"] is True


async def test_root_password_is_explained_not_attempted():
    result = await user_service.set_password("debian", "root", "secret")
    assert result["ok"] is False
    assert "root" in result["reason"].lower() and "not managed" in result["reason"].lower()


async def test_root_cannot_become_the_default_username():
    from controller_actions.user_actions import UserActionsMixin

    class FakeController(UserActionsMixin):
        def __init__(self):
            self.snacks = []

        def show_snack(self, message):
            self.snacks.append(message)

    controller = FakeController()
    assert await controller.set_default_username("root") is False
    assert "root" in controller.snacks[-1].lower()


def test_password_script_uses_openssl_fallback_and_verifies():
    """Void's chpasswd exits 0 without writing shadow; the fallback must
    replace the hash directly and the result must be checked."""
    from services import user_accounts

    script = user_accounts.password_script("kiri", "p@$$ w0rd!")
    assert 'proot_write_sudoers "ALL"' in script
    assert "chpasswd" in script
    assert "openssl passwd -6 -stdin" in script
    assert "proot_replace_shadow_hash" in script
    assert "proot_verify_password" in script
    assert "proot_make_sudo_readable" in script and "chmod 4755" in script
    assert "_proot_before" in script and "_proot_after" in script
    assert "_proot_changed" in script
    assert "mv -f" in script and "cannot replace the old shared sudoers rule" in script
    assert "did not write the password to /etc/shadow" in script


def test_bootstrap_prepares_void_pam_and_shadow():
    from services import user_accounts

    script = user_accounts.bootstrap_script("kiri", "/bin/sh")
    assert "xbps-install -Sy sudo pam-base shadow openssl" in script
    assert "proot_ensure_shadow" in script
    assert "proot_make_sudo_readable" in script and "chmod 4755" in script
    assert 'proot_write_sudoers "NOPASSWD:ALL"' in script
    assert "Defaults:$USER_NAME !targetpw" in script

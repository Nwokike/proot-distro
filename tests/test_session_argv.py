"""Upstream login command parsing contract."""

import pytest
from session_support import GOLDEN_CMD, GOLDEN_CMD_WRAPPED

from services import session_service


async def test_session_argv_parses_env_and_command(monkeypatch):
    monkeypatch.setattr(
        session_service.proot_service, "get_proot_cmd", lambda container: GOLDEN_CMD
    )
    # The host essentials are merged over the guest env — clear them so the
    # parse is deterministic (CI runners set LD_LIBRARY_PATH themselves).
    for key in session_service._HOST_ESSENTIALS:
        monkeypatch.delenv(key, raising=False)

    env, argv = session_service.session_argv("debian")

    assert env["TERM"] == "xterm-256color"
    assert env["HOME"] == "/root"
    assert env["PATH"] == "/usr/bin:/bin"
    assert env["LD_LIBRARY_PATH"].endswith("/files/usr/lib")
    assert argv[0].endswith("libproot.so")
    assert "--change-id=0:0" in argv
    assert argv[-2:] == ["/bin/bash", "-l"]


async def test_session_argv_merges_the_host_essentials(monkeypatch):
    """Proot needs LD_LIBRARY_PATH/PROOT_LOADER; upstream's env is clean."""
    monkeypatch.setattr(
        session_service.proot_service, "get_proot_cmd", lambda container: GOLDEN_CMD
    )
    monkeypatch.setenv("LD_LIBRARY_PATH", "/data/data/app/files/usr/lib")
    monkeypatch.setenv("PROOT_LOADER", "/data/data/app/files/usr/lib/libproot-loader.so")

    env, _argv = session_service.session_argv("debian")
    assert env["LD_LIBRARY_PATH"] == "/data/data/app/files/usr/lib"
    assert env["PROOT_LOADER"].endswith("libproot-loader.so")


async def test_session_argv_rejects_garbage(monkeypatch):
    monkeypatch.setattr(
        session_service.proot_service, "get_proot_cmd", lambda container: "not-a-command"
    )

    with pytest.raises(RuntimeError):
        session_service.session_argv("debian")


async def test_session_argv_rejects_empty_command(monkeypatch):
    monkeypatch.setattr(session_service.proot_service, "get_proot_cmd", lambda c: "env -i")

    with pytest.raises(RuntimeError):
        session_service.session_argv("debian")


async def test_session_argv_handles_upstreams_wrapped_output(monkeypatch):
    """The real --get-proot-cmd format is backslash-newline wrapped."""
    monkeypatch.setattr(
        session_service.proot_service, "get_proot_cmd", lambda container: GOLDEN_CMD_WRAPPED
    )
    for key in session_service._HOST_ESSENTIALS:
        monkeypatch.delenv(key, raising=False)

    env, argv = session_service.session_argv("debian")
    assert env["TERM"] == "xterm-256color"
    assert "n" not in argv
    assert argv[0].endswith("libproot.so")
    assert argv[-2:] == ["/bin/bash", "-l"]


async def test_run_argv_parses_upstream_line(monkeypatch):
    """`run` uses the same printed-line contract (get_proot_cmd=True upstream)."""
    monkeypatch.setattr(
        session_service.proot_service, "run_command_argv", lambda c, a, w=None: GOLDEN_CMD
    )
    for key in session_service._HOST_ESSENTIALS:
        monkeypatch.delenv(key, raising=False)

    env, argv = session_service.run_argv("debian", ["ls", "-l"])

    assert env["TERM"] == "xterm-256color"
    assert argv[0].endswith("libproot.so")
    assert argv[-2:] == ["/bin/bash", "-l"]


def test_hardening_makes_the_termux_only_login_options_real(monkeypatch, tmp_path):
    """Hardening adds Android binds, teardown safety and sysdata stubs. We do
    NOT inject --kernel-release (upstream's login already emits a clean
    3-field backslash utsname fake; our earlier 8-field format broke proot's
    parsing and failed glibc's kernel check on Ubuntu 26.04)."""
    from services.session_service import argv as argv_mod

    monkeypatch.setenv("ANDROID_NATIVE_LIBRARY_DIR", str(tmp_path))
    base_env, base_argv = argv_mod._parse_proot_cmd_line(GOLDEN_CMD)

    _env, hard = argv_mod._harden_session(
        dict(base_env),
        list(base_argv),
        "debian",
        hostname="mybox",
        kernel="6.9.0-mine",
        shared_tmp=True,
    )
    # Our backslash kernel fake is GONE — upstream's default stands.
    assert not any(arg.startswith("--kernel-release=") for arg in hard)
    assert any(arg.startswith("--bind=") and arg.endswith(":/tmp") for arg in hard)
    assert any(
        arg.startswith("--bind=") and "shared-tmp" in arg and arg.endswith(":/tmp") for arg in hard
    )
    assert "--link2symlink" in hard  # normal hardening intact

    _env, isolated = argv_mod._harden_session(
        dict(base_env), list(base_argv), "debian", isolated=True
    )
    assert "--kill-on-exit" in isolated  # teardown safety survives isolation
    assert "--link2symlink" not in isolated
    assert not any("--bind=/dev/urandom" in arg for arg in isolated)


def test_alpine_apk_gets_the_memfd_noexec_bind(monkeypatch, tmp_path):
    """apk-tools 3 silently skips package triggers when memfd exec fails under
    proot — the documented Alpine black-screen cause. Every session (install,
    shell, display, even --isolated) must bind memfd_noexec=2."""
    from pathlib import Path

    from services.session_service import argv as argv_mod

    monkeypatch.setenv("ANDROID_NATIVE_LIBRARY_DIR", str(tmp_path))
    rootfs = tmp_path / "rootfs"
    (rootfs / "sbin").mkdir(parents=True)
    (rootfs / "sbin" / "apk").write_text("", encoding="utf-8")
    env, argv = argv_mod._parse_proot_cmd_line(f"env -i proot --rootfs={rootfs} --cwd=/ /bin/sh -l")

    _env, hard = argv_mod._harden_session(dict(env), list(argv), "alpine")
    bind = next(arg for arg in hard if "memfd_noexec" in arg)
    assert bind.endswith(":/proc/sys/vm/memfd_noexec")
    host = Path(bind.split("=", 1)[1].split(":", 1)[0])
    assert host.read_text(encoding="utf-8").strip() == "2"

    _env, isolated = argv_mod._harden_session(dict(env), list(argv), "alpine", isolated=True)
    assert any("memfd_noexec" in arg for arg in isolated)

    plain = tmp_path / "plain-rootfs"
    plain.mkdir()
    env2, argv2 = argv_mod._parse_proot_cmd_line(
        f"env -i proot --rootfs={plain} --cwd=/ /bin/sh -l"
    )
    _env, debian = argv_mod._harden_session(dict(env2), list(argv2), "debian")
    assert not any("memfd_noexec" in arg for arg in debian)


def test_hardening_keeps_the_qemu_operand_with_its_flag(monkeypatch, tmp_path):
    """Cross-arch logins carry `-q <absolute emulator path>` (upstream
    arch.py). That path is an operand, not the guest command: hardening must
    insert its flags before `-q`, never between the flag and its value."""
    from services.session_service import argv as argv_mod

    monkeypatch.setenv("ANDROID_NATIVE_LIBRARY_DIR", str(tmp_path))
    rootfs = tmp_path / "rootfs"
    rootfs.mkdir()
    env, argv = argv_mod._parse_proot_cmd_line(
        f"env -i proot -q /app/bin/qemu-aarch64 --rootfs={rootfs} --cwd=/ --bind=/a /bin/sh -l"
    )
    _env, hard = argv_mod._harden_session(dict(env), list(argv), "debian")

    assert hard[1:3] == ["-q", "/app/bin/qemu-aarch64"]
    assert hard[-2:] == ["/bin/sh", "-l"]  # the guest command is untouched
    assert "--link2symlink" in hard  # hardening still applied
    assert hard.index("--link2symlink") > hard.index("-q")  # never inside the pair


def test_arch_pacman_sandbox_is_actually_disabled(monkeypatch, tmp_path):
    """The stock pacman.conf has a commented '#DisableSandbox'; a substring
    check used to see it and leave the sandbox on, so pacman failed with
    seccomp/sandbox-user errors under proot."""
    from services.session_service import argv as argv_mod

    monkeypatch.setenv("ANDROID_NATIVE_LIBRARY_DIR", str(tmp_path))
    rootfs = tmp_path / "arch"
    (rootfs / "etc").mkdir(parents=True)
    (rootfs / "var/lib/pacman/local/pacman-7.0.0-1").mkdir(parents=True)
    pacman = rootfs / "etc" / "pacman.conf"
    pacman.write_text(
        "[options]\nHoldPkg = pacman glibc\nCheckSpace\n#DisableSandbox\nDownloadUser = alpm\n",
        encoding="utf-8",
    )
    env, argv = argv_mod._parse_proot_cmd_line(f"env -i proot --rootfs={rootfs} --cwd=/ /bin/sh -l")

    argv_mod._harden_session(dict(env), list(argv), "archlinux")
    text = pacman.read_text(encoding="utf-8")
    assert "\nDisableSandbox\n" in text
    assert "#DisableSandbox" not in text
    assert "DownloadUser = alpm" in text
    assert "DownloadUser = root" not in text
    assert "#CheckSpace" in text

    # A second session must not duplicate the option.
    argv_mod._harden_session(dict(env), list(argv), "archlinux")
    assert pacman.read_text(encoding="utf-8").count("DisableSandbox") == 1


def test_manjaro_pacman6_does_not_get_the_unknown_directive(monkeypatch, tmp_path):
    """pacman 6 warns on DisableSandbox on every command; Manjaro base ships 6."""
    from services.session_service import argv as argv_mod

    monkeypatch.setenv("ANDROID_NATIVE_LIBRARY_DIR", str(tmp_path))
    rootfs = tmp_path / "manjaro"
    (rootfs / "etc").mkdir(parents=True)
    (rootfs / "var/lib/pacman/local/pacman-6.0.2-1").mkdir(parents=True)
    pacman = rootfs / "etc" / "pacman.conf"
    pacman.write_text(
        "[options]\nCheckSpace\n#DisableSandbox\nDownloadUser = alpm\n", encoding="utf-8"
    )
    env, argv = argv_mod._parse_proot_cmd_line(f"env -i proot --rootfs={rootfs} --cwd=/ /bin/sh -l")

    argv_mod._harden_session(dict(env), list(argv), "manjaro")
    text = pacman.read_text(encoding="utf-8")
    assert "\n#DisableSandbox\n" in text
    assert "\nDisableSandbox\n" not in text
    assert "#CheckSpace" in text


def test_shared_tmp_does_not_need_the_fallback_import(monkeypatch, tmp_path):
    """When --rootfs is a real dir the fallback branch is skipped; shared_tmp
    must still build its bind (regression: UnboundLocalError)."""
    from services.session_service import argv as argv_mod

    monkeypatch.setenv("ANDROID_NATIVE_LIBRARY_DIR", str(tmp_path))
    rootfs = tmp_path / "rootfs"
    rootfs.mkdir()
    env, argv = argv_mod._parse_proot_cmd_line(f"env -i proot --rootfs={rootfs} --cwd=/ /bin/sh -l")
    _env, hard = argv_mod._harden_session(dict(env), list(argv), "debian", shared_tmp=True)
    assert any(a.endswith(":/tmp") and "shared-tmp" in a for a in hard)


def test_run_options_carry_work_dir_without_colliding(monkeypatch):
    """The Run dialog may pass work_dir in the options dict; upstream takes it
    as a named argument, so it must be popped (the old shape raised TypeError)."""
    from services.session_service import argv as argv_mod

    captured: dict = {}

    def fake(container, run_args, work_dir=None, **options):
        captured.update(work_dir=work_dir, options=options)
        return GOLDEN_CMD

    monkeypatch.setattr(argv_mod.proot_service, "run_command_argv", fake)
    argv_mod.run_argv("debian", ["echo"], None, {"work_dir": "/work dir", "user": "alice"})
    assert captured["work_dir"] == "/work dir"
    assert captured["options"] == {"user": "alice"}

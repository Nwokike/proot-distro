"""Session argv: upstream login/run command lines + Android hardening."""

from __future__ import annotations

import logging
import os
import re
import shlex
from pathlib import Path

from core import storage_paths
from services import compat_env, desktop_repairs, proot_service

logger = logging.getLogger(__name__)


Env = dict[str, str]
Argv = list[str]
_ASSIGNMENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_HOST_ESSENTIALS = ("LD_LIBRARY_PATH", "PROOT_LOADER", "PROOT_TMP_DIR")


def _pacman_major(rootfs: Path) -> int:
    """The installed pacman major version (0 when unknown).

    pacman 6 rejects the DisableSandbox directive with a warning on every
    command; only 7+ has the sandbox it disables.
    """
    try:
        matches = list((rootfs / "var/lib/pacman/local").glob("pacman-[0-9]*"))
        if not matches:
            return 0
        return int(matches[0].name.split("-", 1)[1].split(".", 1)[0])
    except (OSError, ValueError, IndexError):
        return 0


def _harden_session(
    env: Env,
    argv: Argv,
    container: str,
    *,
    hostname: str | None = None,
    kernel: str | None = None,
    shared_tmp: bool = False,
    isolated: bool = False,
) -> tuple[Env, Argv]:
    """Apply the Android extensions upstream only enables under Termux."""
    if not argv:
        return env, argv

    rootfs_path: Path | None = None
    for token in argv:
        if token.startswith("--rootfs="):
            raw = token[len("--rootfs=") :]
            if raw != ".":
                rootfs_path = Path(raw)
            break

    if rootfs_path is None or not rootfs_path.is_dir():
        candidate = storage_paths.containers_dir() / container / "rootfs"
        if candidate.is_dir():
            rootfs_path = candidate

    shm_bind: str | None = None
    apk_bind: str | None = None
    sysdata_binds: list[str] = []
    if rootfs_path and rootfs_path.is_dir():
        shm = rootfs_path / "tmp"
        shm.mkdir(parents=True, exist_ok=True)
        os.chmod(shm, 0o1777)  # noqa: S103 - sticky bit required for /dev/shm
        shm_bind = f"--bind={shm}:/dev/shm"

        # proot uses this path verbatim; resolve Android's two app-dir spellings.
        l2s = rootfs_path.resolve() / ".l2s"
        if l2s.is_symlink():
            l2s.unlink()  # a planted symlink would send every chain elsewhere
        l2s.mkdir(parents=True, exist_ok=True)
        env["PROOT_L2S_DIR"] = str(l2s)

        # Mask Android SELinux so dpkg doesn't fail on missing transitions.
        proot_service.setup_fake_sysdata(str(rootfs_path))
        sysdata_binds = proot_service.fake_sysdata_bindings(str(rootfs_path))
        compat_env.ensure_profile_script(rootfs_path)
        compat_env.ensure_chromium_dropin(rootfs_path)
        try:
            desktop_repairs.prepare_runtime(rootfs_path)
        except Exception as exc:
            logger.debug("desktop runtime preparation skipped: %r", exc)

        # glibc's preinst needs a clean kernel release for dpkg.
        sysdata_base = rootfs_path.resolve().parent / "sysdata"
        sysdata_base.mkdir(parents=True, exist_ok=True)
        osrelease_file = sysdata_base / "osrelease"
        if not osrelease_file.exists():
            osrelease_file.write_text("6.17.0-proot\n")
        sysdata_binds.append(f"--bind={osrelease_file}:/proc/sys/kernel/osrelease")

        # apk-tools 3 runs package scripts/triggers from a memfd, and that
        # exec fails under proot. It silently skips them, so Alpine never
        # gets gschemas.compiled/gdk-pixbuf loaders and XFCE exits to a
        # black screen. Forcing memfd_noexec=2 makes apk use /lib/apk/exec.
        if any(
            (rootfs_path / path).is_file() for path in ("sbin/apk", "usr/sbin/apk", "usr/bin/apk")
        ):
            memfd = sysdata_base / "memfd_noexec"
            try:
                if not memfd.is_file() or memfd.read_text(encoding="utf-8").strip() != "2":
                    memfd.write_text("2\n", encoding="utf-8")
                apk_bind = f"--bind={memfd}:/proc/sys/vm/memfd_noexec"
            except OSError:
                pass

        # bwrap needs overflowuid/gid; Android blocks them and GTK images fail.
        sysdata_dir = rootfs_path / "sysdata"
        sysdata_dir.mkdir(parents=True, exist_ok=True)
        for name in ("overflowuid", "overflowgid"):
            stub = sysdata_dir / name
            if not stub.exists():
                try:
                    stub.write_text("65534\n", encoding="utf-8")
                except OSError:
                    continue
            sysdata_binds.append(f"--bind={stub}:/proc/sys/kernel/{name}")

        # Minimal containers have no scalable font; bind the bundled DejaVu.
        ttf_dir = storage_paths.support_root() / "runtime" / "ttf"
        if ttf_dir.is_dir():
            guest_fonts = rootfs_path / "root" / ".fonts"
            try:
                guest_fonts.mkdir(parents=True, exist_ok=True)
            except OSError:
                pass
            sysdata_binds.append(f"--bind={ttf_dir}:/root/.fonts")
            # Non-root users cannot read /root/.fonts; expose the same fonts
            # system-wide so every session sees the bundled DejaVu.
            system_fonts = rootfs_path / "usr" / "share" / "fonts" / "proot-distro"
            try:
                system_fonts.mkdir(parents=True, exist_ok=True)
            except OSError:
                pass
            sysdata_binds.append(f"--bind={ttf_dir}:/usr/share/fonts/proot-distro")

        # apt's _apt sandbox user can't read the cache under proot.
        apt_conf_dir = rootfs_path / "etc" / "apt" / "apt.conf.d"
        if apt_conf_dir.is_dir():
            conf_file = apt_conf_dir / "99-proot.conf"
            if not conf_file.exists():
                try:
                    conf_file.write_text(
                        'APT::Sandbox::User "root";\nAcquire::Retries "3";\nDPkg::Lock::Timeout "60";\n',
                        encoding="utf-8",
                    )
                except OSError:
                    pass

        # pacman's seccomp sandbox and alpm user don't work under proot.
        pacman_conf = rootfs_path / "etc" / "pacman.conf"
        if pacman_conf.is_file():
            try:
                text = pacman_conf.read_text(encoding="utf-8", errors="replace")
                original = text
                pacman7 = _pacman_major(rootfs_path) >= 7
                if pacman7:
                    # The stock file has a COMMENTED "#DisableSandbox"; a
                    # plain substring check saw it and left the sandbox on.
                    active = re.search(r"(?m)^\s*DisableSandbox\b", text)
                    if active is None:
                        commented = re.search(r"(?m)^\s*#\s*DisableSandbox\s*$", text)
                        if commented is not None:
                            text = re.sub(
                                r"(?m)^(\s*)#\s*DisableSandbox\s*$",
                                r"\1DisableSandbox",
                                text,
                                count=1,
                            )
                        elif "[options]" in text:
                            text = text.replace("[options]", "[options]\nDisableSandbox", 1)
                        else:
                            text = "[options]\nDisableSandbox\n" + text
                else:
                    # pacman 6 does not know the directive and warns on every
                    # command (Manjaro base).
                    text = re.sub(r"(?m)^(\s*)DisableSandbox\s*$", r"\1#DisableSandbox", text)
                # Android's /proc/mounts is often unreadable to the guest.
                text = re.sub(r"(?m)^\s*CheckSpace\s*$", "#CheckSpace", text)
                # Leave DownloadUser alone: with the sandbox disabled pacman
                # does not switch users; forcing root caused a second error
                # ("switching to sandbox user 'root' failed").
                if text != original:
                    pacman_conf.write_text(text, encoding="utf-8")
            except OSError:
                pass

    # Inject before the guest command; -q takes a path, not a flag.
    inner_idx = len(argv)
    skip_next = False
    for idx, arg in enumerate(argv[1:], start=1):
        if skip_next:
            skip_next = False
            continue
        if arg in ("-q", "--emulator"):
            skip_next = True
            continue
        if not arg.startswith("-"):
            inner_idx = idx
            break

    head = argv[:inner_idx]
    tail = argv[inner_idx:]

    def _add_if_missing(flag: str) -> None:
        if flag not in head:
            head.append(flag)

    is_android = bool(os.environ.get("ANDROID_NATIVE_LIBRARY_DIR") or Path("/data/app").exists())
    if is_android:
        # Upstream's 3-field kernel-release is correct; don't override it.

        # Isolation drops the convenience binds, keeps kill-on-exit.
        if not isolated:
            _add_if_missing("--kill-on-exit")
            _add_if_missing("--link2symlink")
            _add_if_missing("--sysvipc")
            _add_if_missing("-L")
            _add_if_missing("--bind=/dev/urandom:/dev/random")
            _add_if_missing("--bind=/proc/self/fd:/dev/fd")
            _add_if_missing("--bind=/proc/self/fd/0:/dev/stdin")
            _add_if_missing("--bind=/proc/self/fd/1:/dev/stdout")
            _add_if_missing("--bind=/proc/self/fd/2:/dev/stderr")

            if shm_bind:
                _add_if_missing(shm_bind)

            for b in sysdata_binds:
                _add_if_missing(b)
        else:
            _add_if_missing("--kill-on-exit")

        # Package installation must keep working under --isolated too.
        if apk_bind:
            _add_if_missing(apk_bind)

        # --shared-tmp: one app-wide host dir for guest /tmp.
        if shared_tmp:
            try:
                shared = storage_paths.data_root() / "shared-tmp"
                shared.mkdir(parents=True, exist_ok=True)
                shared.chmod(0o1777)
                _add_if_missing(f"--bind={shared}:/tmp")
            except OSError as exc:
                logger.debug("shared_tmp unavailable: %r", exc)

    env.setdefault("TERM", "xterm-256color")
    env.setdefault("COLORTERM", "truecolor")
    # uv hardlinks break through link2symlink; copy avoids it.
    env.setdefault("UV_LINK_MODE", "copy")
    for key, value in compat_env.default_env().items():
        env.setdefault(key, value)
    # A user override is deliberate: it wins over the host/proot value.
    for key, value in compat_env.overrides().items():
        env[key] = value

    return env, head + tail


def _unescape_printed(value: str) -> str:
    """Undo dq() escaping from proot-distro's --get-proot-cmd output.

    shlex.split leaves ``\\$`` and ``\\``` intact inside double quotes, but the
    printed command escapes them for a shell. The app execs argv directly, so
    the guest script must receive ``$``/backtick, not a backslash."""
    return value.replace("\\$", "$").replace("\\`", "`")


def _parse_proot_cmd_line(line: str) -> tuple[Env, Argv]:
    """Parse upstream's printed env line into (env, argv)."""
    line = line.replace(chr(92) + "\r\n", " ").replace(chr(92) + "\n", " ")
    tokens = [_unescape_printed(token) for token in shlex.split(line)]
    if not tokens or tokens[0] != "env":
        raise RuntimeError(
            f"unexpected --get-proot-cmd output (expected 'env -i …'): {line[:200]!r}"
        )
    rest = tokens[1:]
    if rest and rest[0] == "-i":
        rest = rest[1:]
    env: Env = {}
    split_at = len(rest)
    for position, token in enumerate(rest):
        if not _ASSIGNMENT_RE.match(token):
            split_at = position
            break
        key, _, value = token.partition("=")
        env[key] = value
    argv = rest[split_at:]
    if not argv:
        raise RuntimeError(f"--get-proot-cmd printed no command: {line[:200]!r}")
    for key in _HOST_ESSENTIALS:
        value = os.environ.get(key)
        if value:
            env[key] = value
    return env, argv


def _prepare_login_shell(container: str) -> None:
    """Repair a passwd shell before upstream login checks it (Void: no bash)."""
    rootfs = storage_paths.containers_dir() / container / "rootfs"
    if not rootfs.is_dir():
        return
    try:
        desktop_repairs.ensure_login_shell(rootfs)
    except Exception as exc:
        logger.debug("login shell repair skipped for %s: %r", container, exc)


def session_argv(container: str) -> tuple[Env, Argv]:
    """The guest session's (env, argv) with Android hardening."""
    _prepare_login_shell(container)
    env, argv = _parse_proot_cmd_line(proot_service.get_proot_cmd(container))
    return _harden_session(env, argv, container)


def session_argv_with_options(container: str, options: dict | None = None) -> tuple[Env, Argv]:
    """(env, argv) for login with the dialog's upstream options."""
    opts = options or {}
    login_opts: dict[str, object] = {}
    user = str(opts.get("user") or "root").strip()
    if user and user != "root":
        login_opts["user"] = user
    if opts.get("work_dir"):
        login_opts["work_dir"] = str(opts["work_dir"])
    if opts.get("env"):
        login_opts["env"] = [str(item) for item in opts["env"]]
    if opts.get("bind"):
        login_opts["bind"] = [str(item) for item in opts["bind"]]
    for key in ("shared_tmp", "shared_home", "shared_x11", "isolated"):
        if opts.get(key):
            login_opts[key] = True
    if opts.get("emulator"):
        # upstream treats --emulator as a QEMU BINARY PATH, not a flag
        login_opts["emulator"] = str(opts["emulator"])
    if opts.get("hostname"):
        login_opts["hostname"] = str(opts["hostname"])
    if opts.get("kernel"):
        login_opts["kernel"] = str(opts["kernel"])
    if opts.get("fix_low_ports"):
        login_opts["redirect_ports"] = True
    if opts.get("login_cmd"):
        # The guest command after `--` (display scripts, or an explicit shell
        # fallback when the image has no bash).
        login_opts["login_cmd"] = [str(item) for item in opts["login_cmd"]]
    _prepare_login_shell(container)
    line = proot_service.get_proot_cmd_with_options(container, **login_opts)
    env, argv = _parse_proot_cmd_line(line)
    return _harden_session(
        env,
        argv,
        container,
        hostname=str(opts.get("hostname") or "") or None,
        kernel=str(opts.get("kernel") or "") or None,
        shared_tmp=bool(opts.get("shared_tmp")),
        isolated=bool(opts.get("isolated")),
    )


def run_argv(
    container: str,
    run_args: list[str],
    work_dir: str | None = None,
    options: dict | None = None,
) -> tuple[Env, Argv]:
    """(env, argv) for run, upstream-printed then hardened."""
    opts = dict(options or {})
    if "work_dir" in opts:
        work_dir = str(opts.pop("work_dir") or work_dir or "")
    env, argv = _parse_proot_cmd_line(
        proot_service.run_command_argv(container, run_args, work_dir or None, **opts)
    )
    return _harden_session(env, argv, container)


def command_argv(
    container: str, command: list[str], work_dir: str | None = None
) -> tuple[Env, Argv]:
    """(env, argv) for login with an explicit guest command."""
    if not command or not any(token.strip() for token in command):
        raise ValueError("command must not be empty")
    login_opts: dict[str, object] = {"login_cmd": list(command)}
    if work_dir:
        login_opts["work_dir"] = work_dir
    _prepare_login_shell(container)
    line = proot_service.get_proot_cmd_with_options(container, **login_opts)
    env, argv = _parse_proot_cmd_line(line)
    return _harden_session(env, argv, container)

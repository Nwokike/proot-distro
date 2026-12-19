"""Helpers for login/run commands that print a proot command line."""

from __future__ import annotations

import io
import logging
import threading

from services.proot_namespaces import _ns_login_get_proot_cmd, _ns_run
from services.proot_runtime import _CapturedStdout

from ._core import _imp
from ._guard import _no_process_exit

logger = logging.getLogger(__name__)


# Reentrant because the retry path re-enters this function while holding the lock.
_GET_PROOT_CMD_LOCK = threading.RLock()


def _call_get_proot_cmd(module_name: str, fn_name: str, namespace, _retry: bool = True) -> str:
    """Run an upstream get_proot_cmd handler and return the printed command line."""
    module = _imp(module_name)
    fn = getattr(module, fn_name)
    import sys

    with _GET_PROOT_CMD_LOCK:
        stdout_backup = sys.stdout
        stderr_backup = sys.stderr
        captured = _CapturedStdout()
        errors = io.StringIO()
        sys.stdout = captured
        sys.stderr = errors
        try:
            with _no_process_exit():
                fn(namespace)
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 1
            if code != 0:
                reason = errors.getvalue().strip().splitlines()
                detail = reason[-1][:200] if reason else "no output"
                if _retry and "proot utility does not exist" in errors.getvalue().lower():
                    from core import proot_probe

                    if proot_probe.ensure_proot_env(force=True):
                        logger.info("proot payload resolved on retry, retrying %s", fn_name)
                        sys.stdout = stdout_backup
                        sys.stderr = stderr_backup
                        return _call_get_proot_cmd(module_name, fn_name, namespace, _retry=False)
                raise RuntimeError(f"{fn_name} --get-proot-cmd exited {code}: {detail}") from exc
        finally:
            sys.stdout = stdout_backup
            sys.stderr = stderr_backup
    return captured.value


def get_proot_cmd(container: str, _retry: bool = True) -> str:
    """Return the login command line printed by `login --get-proot-cmd`."""
    return _call_get_proot_cmd(
        "proot_distro.commands.login", "command_login", _ns_login_get_proot_cmd(container), _retry
    )


def run_command_argv(
    container: str, run_args: list[str], work_dir: str | None = None, **options
) -> str:
    """Return the run command line printed by `run --get-proot-cmd`."""
    ns = _ns_run(container, list(run_args), work_dir, get_proot_cmd=True, **options)
    return _call_get_proot_cmd("proot_distro.commands.run", "command_run", ns)


def get_proot_cmd_with_options(container: str, **login_opts) -> str:
    """Return the login command line for the given login/run options."""
    return _call_get_proot_cmd(
        "proot_distro.commands.login",
        "command_login",
        _ns_login_get_proot_cmd(container, **login_opts),
    )


def setup_fake_sysdata(rootfs: str) -> None:
    """Create fake /proc and /sys stubs for the rootfs."""
    try:
        sysdata = _imp("proot_distro.sysdata")
        sysdata.setup_fake_sysdata(rootfs)
    except Exception as exc:
        logger.debug("setup_fake_sysdata skipped: %s", exc)


def fake_sysdata_bindings(rootfs: str) -> list[str]:
    """Return bind arguments for the fake /proc and /sys stubs."""
    try:
        sysdata = _imp("proot_distro.sysdata")
        return sysdata.fake_sysdata_bindings(rootfs)
    except Exception as exc:
        logger.debug("fake_sysdata_bindings skipped: %s", exc)
        return []

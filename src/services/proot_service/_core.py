"""Bootstrap, import gate, and command runner for the proot-distro facade."""

from __future__ import annotations

import contextlib
import importlib
import io
import logging
import os
from dataclasses import dataclass
from types import SimpleNamespace

from core import storage_paths
from services.proot_runtime import _LineTee

from ._guard import ProotUnavailable, _no_process_exit

logger = logging.getLogger(__name__)


_BOOTSTRAPPED = False

_NO_EXEC_MODULES = frozenset({"proot_distro.commands.login", "proot_distro.commands.run"})


@dataclass
class Outcome:
    ok: bool
    detail: str
    output: str = ""


def bootstrap() -> None:
    """Initialize the environment required before importing proot_distro."""
    global _BOOTSTRAPPED
    if _BOOTSTRAPPED:
        return
    from core import posixdb

    posixdb.ensure()
    posixdb.ensure_signal_safe()
    os.environ.update(storage_paths.env_contract())
    from core import proot_probe

    proot_probe.ensure_proot_env()
    _BOOTSTRAPPED = True


def available() -> bool:
    bootstrap()
    try:
        importlib.import_module("proot_distro")
    except Exception:
        return False
    return True


def _imp(module_name: str):
    """Import an upstream module after bootstrap."""
    bootstrap()
    try:
        return importlib.import_module(module_name)
    except Exception as exc:
        raise ProotUnavailable(f"proot_distro unavailable: {exc!r}") from exc


def _run_command(
    module_name: str, fn_name: str, namespace: SimpleNamespace, on_line=None
) -> Outcome:
    """Run an upstream command handler and capture its output."""
    # login/run without get_proot_cmd=True end in os.execvpe and would replace the app process.
    if module_name in _NO_EXEC_MODULES and not getattr(namespace, "get_proot_cmd", False):
        raise ProotUnavailable(
            f"refusing in-process {module_name}.{fn_name} without get_proot_cmd=True: "
            "upstream ends in os.execvpe and would replace the app process"
        )
    module = _imp(module_name)
    fn = getattr(module, fn_name)
    buf = io.StringIO()
    tee: _LineTee | None = None
    try:
        if on_line is not None:
            tee = _LineTee(on_line)
            with (
                contextlib.redirect_stdout(buf),
                contextlib.redirect_stderr(tee),
                _no_process_exit(),
            ):
                fn(namespace)
        else:
            with (
                contextlib.redirect_stdout(buf),
                contextlib.redirect_stderr(buf),
                _no_process_exit(),
            ):
                fn(namespace)
        captured = buf.getvalue() + (tee.getvalue() if tee is not None else "")
        return Outcome(True, "completed", captured)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else 1
        captured = buf.getvalue() + (tee.getvalue() if tee is not None else "")
        if code == 0:
            return Outcome(True, "no-op", captured)
        return Outcome(False, f"proot-distro exited {code}", captured)
    except Exception as exc:
        captured = buf.getvalue() + (tee.getvalue() if tee is not None else "")
        return Outcome(False, f"{exc}", captured)

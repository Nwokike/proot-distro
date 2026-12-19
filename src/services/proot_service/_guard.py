"""Process-exit containment for in-process upstream calls.

In the packaged app, sys.exit may be replaced by a host bridge that exits the process without
raising SystemExit. This guard temporarily replaces exit/exec hooks so upstream code cannot
terminate or replace the app process during an in-process call.
"""

from __future__ import annotations

import contextlib
import os
import threading


class ProotUnavailable(RuntimeError):
    """Raised when proot-distro cannot be used in the current runtime."""


# In packaged builds sys.exit may be patched to a host bridge that returns without raising SystemExit.
# Replace exit/exec hooks during in-process upstream calls so exit attempts raise instead of terminating the app.
_EXEC_NAMES = (
    "execv",
    "execve",
    "execvp",
    "execvpe",
    "execl",
    "execle",
    "execlp",
    "execlpe",
)
_EXIT_LOCK = threading.Lock()
_EXIT_STATE = {"depth": 0, "saved": None}


def _raising_exit(code=0):
    raise SystemExit(code)


def _raising_exec(*_args, **_kwargs):
    raise ProotUnavailable(
        "in-process upstream call tried to os.exec* the app process "
        "(login/run must run with get_proot_cmd=True and be spawned on a PTY)"
    )


def _raising__exit(*_args, **_kwargs):
    raise ProotUnavailable("in-process upstream call tried os._exit")


@contextlib.contextmanager
def _no_process_exit():
    """Make sys.exit / os.exec* / os._exit raise instead of terminating the process.

    Active only while an upstream command handler runs in-process. The guard is refcounted so
    nested uses restore the original hooks when the outermost section exits.
    """
    import sys

    with _EXIT_LOCK:
        if _EXIT_STATE["depth"] == 0:
            _EXIT_STATE["saved"] = (
                sys.exit,
                {name: getattr(os, name) for name in _EXEC_NAMES},
                os._exit,
            )
            sys.exit = _raising_exit
            for name in _EXEC_NAMES:
                setattr(os, name, _raising_exec)
            os._exit = _raising__exit
        _EXIT_STATE["depth"] += 1
    try:
        yield
    finally:
        with _EXIT_LOCK:
            _EXIT_STATE["depth"] -= 1
            if _EXIT_STATE["depth"] == 0 and _EXIT_STATE["saved"] is not None:
                saved_exit, saved_exec, saved__exit = _EXIT_STATE["saved"]
                sys.exit = saved_exit
                for name, fn in saved_exec.items():
                    setattr(os, name, fn)
                os._exit = saved__exit
                _EXIT_STATE["saved"] = None


# login/run with get_proot_cmd=False end in os.execvpe and would replace the app process.

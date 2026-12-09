"""Total physical RAM, for desktop recommendations only (never a block)."""

from __future__ import annotations

from pathlib import Path


def total_ram_mb() -> int | None:
    try:
        from flet_x11.paths import _activity
        from jnius import autoclass

        activity = _activity()
        Context = autoclass("android.content.Context")
        manager = activity.getSystemService(Context.ACTIVITY_SERVICE)
        info = autoclass("android.app.ActivityManager$MemoryInfo")()
        manager.getMemoryInfo(info)
        return int(info.totalMem) // (1024 * 1024)
    except Exception:
        pass
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) // 1024
    except Exception:
        return None
    return None

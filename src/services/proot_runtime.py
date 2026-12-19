"""Output capture used by the proot-distro command facade."""

from __future__ import annotations

import io


class _LineTee(io.TextIOBase):
    """stderr stand-in that forwards each line to `on_line` and keeps the full text."""

    def __init__(self, on_line):
        self._on_line = on_line
        self._buf = io.StringIO()

    def write(self, data: str) -> int:
        self._buf.write(data)
        if data.strip():
            for line in data.splitlines():
                if line.strip():
                    self._on_line(line)
        return len(data)

    def flush(self) -> None:  # pragma: no cover - trivial
        return None

    def getvalue(self) -> str:
        return self._buf.getvalue()


class _CapturedStdout:
    """sys.stdout stand-in with a `.buffer` attribute for code that writes bytes."""

    def __init__(self) -> None:
        self.buffer = io.BytesIO()

    def write(self, data: str) -> int:
        return self.buffer.write(data.encode("utf-8", errors="replace"))

    def flush(self) -> None:  # pragma: no cover - trivial
        return None

    @property
    def value(self) -> str:
        return self.buffer.getvalue().decode("utf-8", errors="replace")

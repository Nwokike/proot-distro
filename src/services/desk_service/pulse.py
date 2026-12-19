"""PulseAudio configuration and command construction."""

from __future__ import annotations

from pathlib import Path

from core import storage_paths

from .x11_paths import (
    PULSE_TCP_PORT,
    _payload_env,
    ensure_pa_libs,
    module_path,
    pulseaudio_binary,
)


def write_pulse_config(
    runtime: Path,
    *,
    mic: bool = True,
    latency_ms: int = 0,
    pm: int = 2,
    rate: int = 0,
    no_close_hack: bool = False,
    mic_rate: int = 0,
    mic_format: str = "",
    mic_channels: int = 0,
) -> Path:
    """Write the PulseAudio script that loads bundled modules by absolute path and serves loopback TCP."""
    pa_dir = runtime / "pulse"
    pa_dir.mkdir(parents=True, exist_ok=True)
    sink_args = " sink_name=output"
    if int(latency_ms) > 0:
        sink_args += f" latency={int(latency_ms)}"
    sink_args += f" pm={int(pm)}"
    if int(rate) > 0:
        sink_args += f" rate={int(rate)}"
    if no_close_hack:
        sink_args += " no_close_hack=1"
    lines = [
        f"load-module {module_path('module-aaudio-sink.so')}{sink_args}",
        f"load-module {module_path('module-null-sink.so')} sink_name=fallback",
    ]
    if mic:
        mic_args = " source_name=mic"
        for key, value in (
            ("rate", int(mic_rate)),
            ("channels", int(mic_channels)),
        ):
            if value > 0:
                mic_args += f" {key}={value}"
        if mic_format:
            mic_args += f" format={mic_format}"
        lines.append(f"load-module {module_path('module-sles-source.so')}{mic_args}")
        lines.append("set-default-source mic")
    lines.append(
        f"load-module {module_path('module-native-protocol-tcp.so')}"
        f" port={PULSE_TCP_PORT} listen=127.0.0.1"
        " auth-ip-acl=127.0.0.1 auth-anonymous=1"
    )
    path = pa_dir / "default.pa"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def pulseaudio_command(
    *,
    mic: bool = True,
    latency_ms: int = 0,
    pm: int = 2,
    rate: int = 0,
    no_close_hack: bool = False,
    mic_rate: int = 0,
    mic_format: str = "",
    mic_channels: int = 0,
    resample_method: str = "",
) -> tuple[list[str], dict[str, str]]:
    """Return the PulseAudio daemon argv and environment.

    The caller must obtain RECORD_AUDIO permission before enabling the mic.
    """
    binary = pulseaudio_binary()
    runtime = storage_paths.support_root() / "runtime"
    script = write_pulse_config(
        runtime,
        mic=mic,
        latency_ms=latency_ms,
        pm=pm,
        rate=rate,
        no_close_hack=no_close_hack,
        mic_rate=mic_rate,
        mic_format=mic_format,
        mic_channels=mic_channels,
    )
    env = _payload_env(binary.parent)
    pa_libs = ensure_pa_libs()
    env["LD_LIBRARY_PATH"] = str(pa_libs)
    argv = [
        str(binary),
        *([f"--resample-method={resample_method}"] if resample_method else []),
        "--daemonize=no",
        "--exit-idle-time=-1",
        "--disallow-exit=1",
        "--use-pid-file=false",
        "--fail=0",
        "-n",
        f"--file={script}",
    ]
    return argv, env


def probe_pulseaudio() -> bool:
    """True when the daemon answers on the loopback TCP port."""
    import socket

    try:
        with socket.create_connection(("127.0.0.1", PULSE_TCP_PORT), timeout=0.5):
            return True
    except OSError:
        return False

"""The app-side display options (audio and guest notifications).

Rendering, touch mode, extra keys, clipboard and PiP live in Termux:X11's own
Preferences screen (reachable from the sheet and the Display row). The native
X server has no quality/compression/fps/depth knobs: it renders straight to the
Android Surface, so those Xvnc/noVNC options are gone. Every remaining value
here threads 1:1 into PulseAudio module args.
"""

from __future__ import annotations

import flet as ft

from components.ui import pill_dropdown
from core import theme, tokens
from core.state import state

from .common import _set_setting, _switch_row


def _pill(
    key: str,
    label: str,
    icon: ft.Icons,
    choices: tuple[tuple[str, str], ...],
    *,
    default: str,
    tooltip: str = "",
    on_change=None,
) -> ft.Control:
    current = str((state.display_settings or {}).get(key, default))
    values = [value for value, _text in choices]
    if current not in values:
        values.append(current)  # a saved custom value must stay selectable
    labels = dict(choices)
    return pill_dropdown(
        label,
        icon,
        values,
        current,
        lambda value, k=key: _set_setting(k, value, on_change),
        tooltip=tooltip,
        labels=labels,
    )


def _row(controls: list[ft.Control]) -> ft.Row:
    return ft.Row(controls=controls, spacing=tokens.SPACE_SM, wrap=True)


def _advanced_display_controls(on_change=None) -> ft.Control:
    """Real PulseAudio options — each threads 1:1 into the module lines."""
    from functools import partial

    pill = partial(_pill, on_change=on_change)
    switcher = partial(_switch_row, on_change=on_change)
    return ft.Column(
        controls=[
            ft.Text(
                "Audio and notifications",
                size=tokens.FONT_SM,
                weight=ft.FontWeight.W_600,
            ),
            ft.Text(
                "Playback, microphone and guest notifications, applied when the display starts.",
                size=tokens.FONT_XXS,
                color=theme.text_dim(),
            ),
            _row(
                [
                    pill(
                        "audio_pm",
                        "Audio mode",
                        ft.Icons.GRAPHIC_EQ_ROUNDED,
                        (("2", "Low latency"), ("1", "Power saving"), ("0", "Balanced")),
                        default="2",
                        tooltip="AAudio performance mode (pm=)",
                    ),
                    pill(
                        "audio_latency_ms",
                        "Audio latency",
                        ft.Icons.AV_TIMER_ROUNDED,
                        (("0", "Default"), ("40", "40 ms"), ("80", "80 ms"), ("125", "125 ms")),
                        default="0",
                        tooltip="AAudio latency= (0-2000 ms)",
                    ),
                    pill(
                        "audio_rate",
                        "Speaker rate",
                        ft.Icons.SPEAKER_ROUNDED,
                        (("0", "Default"), ("44100", "44.1 kHz"), ("48000", "48 kHz")),
                        default="0",
                        tooltip="AAudio sink rate=",
                    ),
                ]
            ),
            _row(
                [
                    pill(
                        "mic_rate",
                        "Mic rate",
                        ft.Icons.MIC_ROUNDED,
                        (
                            ("0", "Default"),
                            ("16000", "16 kHz"),
                            ("44100", "44.1 kHz"),
                            ("48000", "48 kHz"),
                        ),
                        default="0",
                        tooltip="sles-source rate=",
                    ),
                    pill(
                        "mic_format",
                        "Mic format",
                        ft.Icons.GRAPHIC_EQ_ROUNDED,
                        (("", "Default"), ("s16le", "s16le"), ("float32le", "float32le")),
                        default="",
                        tooltip="sles-source format=",
                    ),
                    pill(
                        "mic_channels",
                        "Mic channels",
                        ft.Icons.SURROUND_SOUND_ROUNDED,
                        (("0", "Default"), ("1", "Mono"), ("2", "Stereo")),
                        default="0",
                        tooltip="sles-source channels= (0-8)",
                    ),
                ]
            ),
            _row(
                [
                    pill(
                        "resample_method",
                        "Resampler",
                        ft.Icons.TUNE_ROUNDED,
                        (
                            ("", "Default"),
                            ("speex-float-1", "Speex fast"),
                            ("speex-float-5", "Speex HQ"),
                            ("soxr-hq", "SoXR HQ"),
                        ),
                        default="",
                        tooltip="PulseAudio --resample-method",
                    ),
                    switcher("Microphone when the display starts", "mic", True),
                    switcher("AAudio workaround", "audio_no_close_hack", False),
                    switcher(
                        "Forward guest notifications",
                        "forward_guest_notifications",
                        True,
                    ),
                    switcher("Fill manual display windows", "fill_screen", True),
                ]
            ),
            ft.Text(
                "The microphone is on when the display starts and can be turned off from the "
                "notification or the Running row. Apps see it from the beginning.",
                size=tokens.FONT_XXS,
                color=theme.text_dim(),
            ),
        ],
        spacing=tokens.SPACE_XS,
        tight=True,
    )

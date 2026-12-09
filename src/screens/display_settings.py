"""Inline builders for every real Termux:X11 display option.

The controls are rendered in the Settings page and inside the open-display
sheet, not in a separate settings dialog. Values and allowed choices come from
``x11_options``; applying them persists the shared-preferences XML and notifies
a running display through Termux:X11's own receiver.
"""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from components.ui import house_field, pill_dropdown, switch_row
from core import theme, tokens
from services.desk_service import x11_options, x11_prefs


def _visible(option: x11_options.X11Option, values: dict, facts: dict) -> bool:
    rule = option.visible_if
    if not rule:
        return True
    if rule.startswith("resolution:"):
        return str(values.get("displayResolutionMode")) == rule.split(":", 1)[1]
    if rule.startswith("sdk:"):
        sdk = int(facts.get("sdk") or 0)
        return not sdk or sdk >= int(rule.split(":", 1)[1])
    if rule == "stylus":
        return bool(facts.get("stylus"))
    if rule == "dex":
        return bool(facts.get("dex"))
    return True


def _enabled(option: x11_options.X11Option, values: dict, facts: dict) -> bool:
    rule = option.enabled_if
    if not rule:
        return True
    if rule.startswith("resolution:"):
        return str(values.get("displayResolutionMode")) in rule.split(":", 1)[1].split(",")
    if rule == "touchpad":
        return str(values.get("touchMode")) == "1"
    if rule == "touchpad-scaled":
        return (
            str(values.get("touchMode")) == "1"
            and str(values.get("displayResolutionMode")) != "native"
        )
    if rule == "not-accessibility-auto":
        return not values.get("enableAccessibilityServiceAutomatically")
    if rule == "not-dex":
        return not values.get("dexMetaKeyCapture")
    if rule == "intercepting":
        return bool(
            values.get("dexMetaKeyCapture")
            or values.get("enableAccessibilityServiceAutomatically")
            or facts.get("accessibility")
        )
    if rule == "accessibility":
        return bool(
            values.get("enableAccessibilityServiceAutomatically") or facts.get("accessibility")
        )
    return True


def build_display_options_panel(
    page: ft.Page,
    methods,
    *,
    groups: tuple[str, ...] | None = None,
    on_apply: Callable[[], None] | None = None,
) -> ft.Control:
    """Render the real options inline; changes persist and apply live.

    In a component (Settings) the panel is frozen, so `on_apply` must trigger
    a parent re-render; in an imperative dialog the panel is mutable and
    reloads itself.
    """
    try:
        x11_prefs.ensure_defaults()
    except Exception:
        pass
    values = x11_prefs.read_all()
    facts = x11_prefs.capabilities()
    selected = groups or x11_options.GROUP_ORDER
    panel = ft.Column(spacing=tokens.SPACE_SM, tight=True)

    def _apply(option: x11_options.X11Option, value: object) -> None:
        if option.key == "extra_keys_config" and not str(value).strip():
            value = x11_prefs.extra_keys_default()
            if not value:
                methods.show_snack("could not read the built-in extra-keys layout")
                return
        if value == values.get(option.key):
            return
        if not x11_prefs.apply({option.key: value}):
            if option.key == "enableAccessibilityServiceAutomatically":
                methods.show_snack("grant WRITE_SECURE_SETTINGS over ADB to enable this option")
            elif option.key == "displayResolutionCustom":
                methods.show_snack("use WIDTHxHEIGHT, for example 1600x900")
            else:
                methods.show_snack(f"could not save {option.label.lower()}")
            _applied()  # a rejected switch must snap back to the stored value
            return
        values[option.key] = value
        _applied()

    def _applied() -> None:
        if on_apply is not None:
            on_apply()
        else:
            _reload()

    def _option_row(option: x11_options.X11Option) -> ft.Control:
        value = values.get(option.key, option.default)
        enabled = _enabled(option, values, facts)
        control: ft.Control
        if option.kind == "bool":
            control = switch_row(
                option.label,
                bool(value),
                lambda e, o=option: _apply(o, bool(e.control.value)),
                tooltip=option.summary,
            )
            if not enabled:
                control = ft.Container(content=control, disabled=True)
        elif option.kind == "list":
            labels = dict(option.choices)
            control = ft.Column(
                controls=[
                    ft.Text(option.label, size=tokens.FONT_XS, color=theme.text_dim()),
                    pill_dropdown(
                        option.label,
                        ft.Icons.TUNE_ROUNDED,
                        [key for key, _text in option.choices],
                        str(value),
                        lambda selected, o=option: _apply(o, selected),
                        tooltip=option.summary or option.label,
                        labels=labels,
                    ),
                ],
                spacing=tokens.SPACE_XXS,
                tight=True,
            )
            if not enabled:
                control = ft.Container(content=control, disabled=True)
        elif option.kind == "int":

            def _done(e, o=option) -> None:
                step = max(1, int(o.step))
                snapped = int(round(float(e.control.value) / step) * step)
                snapped = max(int(o.minimum), min(int(o.maximum), snapped))
                _apply(o, snapped)

            control = ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.Text(
                                option.label,
                                size=tokens.FONT_XS,
                                color=theme.text(),
                                expand=True,
                            ),
                            ft.Text(
                                f"{int(value)}{option.suffix}",
                                size=tokens.FONT_XS,
                                color=theme.text_dim(),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Slider(
                        min=float(option.minimum),
                        max=float(option.maximum),
                        divisions=max(
                            1,
                            (int(option.maximum) - int(option.minimum)) // max(1, option.step),
                        ),
                        value=float(int(value)),
                        label=f"{int(value)}{option.suffix}",
                        on_change_end=_done,
                        disabled=not enabled,
                    ),
                ],
                spacing=tokens.SPACE_XXS,
                tight=True,
            )
        else:
            multiline = option.key == "extra_keys_config"
            initial = str(value)
            if option.key == "extra_keys_config" and not initial:
                initial = x11_prefs.extra_keys_default()
            control = house_field(
                label=option.label,
                hint=option.summary,
                value=initial,
                multiline=multiline,
                min_lines=3 if multiline else None,
                max_lines=8 if multiline else None,
                on_submit=lambda e, o=option: _apply(o, e.control.value),
                on_blur=lambda e, o=option: _apply(o, e.control.value),
            )
            if not enabled:
                control = ft.Container(content=control, disabled=True)
        if option.summary and option.kind != "string":
            control = ft.Column(
                controls=[
                    control,
                    ft.Text(option.summary, size=tokens.FONT_XXS, color=theme.text_dim()),
                ],
                spacing=tokens.SPACE_XXS,
                tight=True,
            )
        return control

    def _group(group: str) -> ft.Control | None:
        options = [
            option
            for option in x11_options.options_for(group)
            if not option.hidden and _visible(option, values, facts)
        ]
        if not options:
            return None
        return ft.Column(
            controls=[
                ft.Text(group, size=tokens.FONT_SM, weight=ft.FontWeight.W_600),
                *[_option_row(option) for option in options],
            ],
            spacing=tokens.SPACE_XS,
            tight=True,
        )

    def _actions() -> ft.Control:
        return ft.Row(
            controls=[
                ft.TextButton(
                    "Termux:X11 preferences",
                    icon=ft.Icons.TUNE_ROUNDED,
                    on_click=lambda _e: page.run_task(methods.open_x11_settings, None),
                ),
                ft.TextButton(
                    "Android accessibility settings",
                    icon=ft.Icons.ACCESSIBILITY_ROUNDED,
                    on_click=lambda _e: x11_prefs.open_accessibility_settings(),
                ),
            ],
            spacing=tokens.SPACE_SM,
            wrap=True,
        )

    def _rows() -> list[ft.Control]:
        rows: list[ft.Control] = [
            ft.Text(
                "Native follows the current window size and rotation. "
                "Exact/Custom fix a resolution; Stretch and Adjust apply to those.",
                size=tokens.FONT_XXS,
                color=theme.text_dim(),
            )
        ]
        groups_controls = [group for group in (_group(name) for name in selected) if group]
        for index, group in enumerate(groups_controls):
            if index:
                rows.append(ft.Divider(height=1, color=theme.glass_border()))
            rows.append(group)
        if groups is None:
            rows.append(_actions())
        return rows

    def _reload() -> None:
        rows = _rows()
        panel.controls = rows
        try:
            panel.update()
        except RuntimeError:
            pass

    _reload()
    return panel

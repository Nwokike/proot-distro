"""Display settings: every native Termux:X11 option, rendered from the table.

The rows come from ``x11_options.OPTIONS`` — the same keys, defaults and
allowed values as Termux:X11's own preferences. Nothing is invented here; the
screen is a renderer for that table. Changes go through ``x11_prefs.apply`` so
a running display reloads them immediately.
"""

from __future__ import annotations

import flet as ft

from components.ui import house_field, switch_row
from core import theme, tokens
from services.desk_service import x11_options, x11_prefs

from .display_sheets.common import _dialog_height, _sheet_width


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


def _dropdown(
    option: x11_options.X11Option, value: str, on_select, *, disabled: bool
) -> ft.Dropdown:
    return ft.Dropdown(
        label=option.label,
        value=str(value),
        options=[ft.DropdownOption(key=key, text=text) for key, text in option.choices],
        on_select=lambda e: on_select(e.control.value),
        disabled=disabled,
        text_size=tokens.FONT_XS,
        dense=True,
        filled=True,
        fill_color=ft.Colors.with_opacity(tokens.OPACITY_TINT, theme.text()),
        border=ft.OutlineInputBorder(
            border_radius=tokens.RADIUS_MD,
            side=ft.BorderSide(0),
        ),
        content_padding=ft.Padding(
            tokens.SPACE_MD, tokens.SPACE_XS, tokens.SPACE_MD, tokens.SPACE_XS
        ),
        menu_height=320,
        enable_search=True,
    )


def _slider(option: x11_options.X11Option, value: int, on_change, *, disabled: bool) -> ft.Control:
    def _done(e) -> None:
        raw = float(e.control.value)
        step = max(1, int(option.step))
        snapped = int(round(raw / step) * step)
        snapped = max(int(option.minimum), min(int(option.maximum), snapped))
        on_change(snapped)

    return ft.Column(
        controls=[
            ft.Row(
                controls=[
                    ft.Text(option.label, size=tokens.FONT_XS, color=theme.text()),
                    ft.Text(
                        f"{value}{option.suffix}",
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
                    1, (int(option.maximum) - int(option.minimum)) // max(1, option.step)
                ),
                value=float(value),
                label=f"{value}{option.suffix}",
                on_change_end=_done,
                disabled=disabled,
            ),
        ],
        spacing=tokens.SPACE_XXS,
        tight=True,
    )


def show_display_settings(page: ft.Page, methods, key: str | None = None) -> None:
    """Open the complete native display option surface."""
    values = x11_prefs.read_all()
    facts = x11_prefs.capabilities()
    expanded = {group: group == x11_options.OUTPUT for group in x11_options.GROUP_ORDER}
    dlg: ft.AlertDialog

    def _reload() -> None:
        rows: list[ft.Control] = [
            *_intro(),
            _actions(),
            *_groups(),
        ]
        body.controls = rows
        if dlg.open:
            dlg.update()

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
                methods.show_snack(f"could not apply {option.label.lower()}")
            _reload()  # a rejected switch must snap back to the stored value
            return
        values[option.key] = value
        _reload()

    def _option_row(option: x11_options.X11Option) -> ft.Control:
        value = values.get(option.key, option.default)
        disabled = not _enabled(option, values, facts)
        control: ft.Control
        if option.kind == "bool":
            control = switch_row(
                option.label,
                bool(value),
                lambda e, o=option: _apply(o, bool(e.control.value)),
                tooltip=option.summary,
            )
            if disabled:
                control = ft.Container(content=control, disabled=True)
        elif option.kind == "list":
            control = _dropdown(
                option,
                str(value),
                lambda v, o=option: _apply(o, v),
                disabled=disabled,
            )
        elif option.kind == "int":
            control = _slider(
                option,
                int(value),
                lambda v, o=option: _apply(o, v),
                disabled=disabled,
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
            if disabled:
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

    def _groups() -> list[ft.Control]:
        groups: list[ft.Control] = []
        for group in x11_options.GROUP_ORDER:
            options = [
                option
                for option in x11_options.options_for(group)
                if _visible(option, values, facts)
            ]
            if not options:
                continue
            groups.append(
                ft.ExpansionTile(
                    title=ft.Text(group, size=tokens.FONT_SM, weight=ft.FontWeight.W_600),
                    expanded=expanded.get(group, False),
                    maintain_state=True,
                    on_change=lambda e, g=group: expanded.__setitem__(g, bool(e.control.expanded)),
                    controls=[_option_row(option) for option in options],
                )
            )
        return groups

    def _intro() -> list[ft.Control]:
        rows = [
            ft.Text(
                "Rendering, input, keyboard and extra-key options are Termux:X11's own; "
                "changes apply to the running display immediately.",
                size=tokens.FONT_XXS,
                color=theme.text_dim(),
            )
        ]
        if values.get("storeSecondaryDisplayPreferencesSeparately"):
            rows.append(
                ft.Text(
                    "Secondary-display preferences are stored per display; open "
                    "Termux:X11 preferences on that display to edit its own set.",
                    size=tokens.FONT_XXS,
                    color=theme.text_dim(),
                )
            )
        return rows

    def _actions() -> ft.Control:
        return ft.Row(
            controls=[
                ft.OutlinedButton(
                    "Termux:X11 preferences",
                    icon=ft.Icons.TUNE_ROUNDED,
                    on_click=lambda _e: page.run_task(methods.open_x11_settings, key),
                ),
                ft.OutlinedButton(
                    "Accessibility settings",
                    icon=ft.Icons.ACCESSIBILITY_ROUNDED,
                    on_click=lambda _e: x11_prefs.open_accessibility_settings(),
                ),
            ],
            spacing=tokens.SPACE_SM,
            wrap=True,
        )

    body = ft.Column(
        controls=[*_intro(), _actions(), *_groups()],
        spacing=tokens.SPACE_SM,
        tight=True,
        width=_sheet_width(page),
    )
    dlg = ft.AlertDialog(
        title=ft.Text("Display settings", size=tokens.FONT_LG, weight=ft.FontWeight.BOLD),
        content=ft.Column(
            controls=[body],
            scroll=ft.ScrollMode.AUTO,
            width=_sheet_width(page),
            height=_dialog_height(page),
        ),
        actions=[ft.TextButton("Close", on_click=lambda _e: page.pop_dialog())],
    )
    page.show_dialog(dlg)

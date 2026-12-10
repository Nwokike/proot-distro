"""Desktop chooser: XFCE and LXQt, plus user-defined desktops and sizes."""

from __future__ import annotations

import flet as ft

from components.ui import house_field
from core import theme, tokens
from core.state import state
from screens.display_sheets.common import _dialog_height, _sheet_width
from services import desktop_catalog
from services.desk_service import provision


def _user_recipe(recipe_id: str) -> dict | None:
    for item in state.desktop_recipes or []:
        if isinstance(item, dict) and str(item.get("id")) == recipe_id:
            return item
    return None


def _recipes(pm: str | None = None) -> list:
    recipes = [recipe for recipe in desktop_catalog.BUILTIN_RECIPES if pm not in recipe.blocked_pms]
    for item in state.desktop_recipes or []:
        if not isinstance(item, dict):
            continue
        try:
            recipes.append(desktop_catalog.from_user(item))
        except TypeError, ValueError:
            continue
    return recipes


def _recommended(pm: str | None) -> str | None:
    if desktop_catalog.available(desktop_catalog.XFCE, pm):
        return "xfce"
    if desktop_catalog.available(desktop_catalog.LXQT, pm):
        return "lxqt"
    return None


def _header_text(recommended: str | None, pm: str | None) -> str:
    if recommended == "xfce":
        text = "XFCE recommended · LXQt is the lighter option"
    elif recommended == "lxqt":
        text = "LXQt recommended · XFCE cannot start under proot here"
    else:
        text = "No built-in desktop is available for this container"
    return text + (f" · package manager: {pm}" if pm else " · no package manager detected")


def _size_text(recipe, sizes: dict, calculating: bool = False) -> str:
    if recipe.source == "user":
        return "Custom desktop"
    if calculating:
        return "calculating exact size… (shared packages are reused)"
    exact = sizes.get(recipe.id)
    if exact is not None:
        download = int(exact.get("download_mb") or 0)
        installed = int(exact.get("installed_mb") or 0)
        if not download and not installed:
            return "no new download; shared packages are already installed"
        if download and installed:
            return f"~{download} MB download · ~{installed} MB installed (exact for this container)"
        if download:
            return f"~{download} MB download (exact for this container)"
        return f"~{installed} MB installed (exact for this container)"
    download = recipe.download_mb
    installed = recipe.disk_mb
    if download and installed:
        return (
            f"~{download} MB first install · ~{installed} MB installed "
            "(estimate; shared packages are reused)"
        )
    if download:
        return f"~{download} MB first install (estimate; shared packages are reused)"
    return "Size unknown until calculated"


def show_desktop_install_sheet(
    page: ft.Page, methods, container: str, caps: dict, select_id: str | None = None
) -> None:
    pm = provision.package_manager_for(caps)
    recommended = _recommended(pm)
    recipes = _recipes(pm)
    fallback = recipes[0].id if recipes else "xfce"
    if select_id:
        selected = next(
            (item.id for item in recipes if item.id == select_id), recommended or fallback
        )
    else:
        selected = recommended or fallback
    ui: dict = {"selected": selected, "scripts": {}, "sizes": {}, "calculating": set()}

    def _recipe(recipe_id: str):
        return next((item for item in recipes if item.id == recipe_id), None)

    def _default_script(recipe) -> str:
        if recipe is None:
            return ""
        if recipe.source == "user":
            item = _user_recipe(recipe.id) or {}
            return str(item.get("install_script") or "")
        try:
            return provision.install_script(caps, recipe.id)
        except Exception as exc:
            return f"# {exc}\n"

    def _script(recipe) -> str:
        return ui["scripts"].setdefault(recipe.id, _default_script(recipe))

    def _can_install(recipe) -> bool:
        if recipe is None:
            return False
        if recipe.install_mode == "register":
            return True
        script = _script(recipe).strip()
        if not script:
            return False
        if recipe.source == "user":
            return True
        return desktop_catalog.available(recipe, pm) or script != _default_script(recipe).strip()

    def _note(recipe) -> str:
        if recipe.source == "user":
            return f"Starts: {recipe.start_command}"
        if not desktop_catalog.available(recipe, pm):
            return (
                "Not available for this package manager; edit the script, or add a "
                "desktop with its own start command."
            )
        return ""

    def _badge(text: str) -> ft.Control:
        return ft.Container(
            content=ft.Text(text, size=tokens.FONT_XXS, color=theme.primary()),
            bgcolor=ft.Colors.with_opacity(tokens.OPACITY_TINT, theme.primary()),
            border_radius=tokens.RADIUS_PILL,
            padding=ft.Padding(tokens.SPACE_XS, 0, tokens.SPACE_XS, 0),
        )

    def _row(recipe) -> ft.Control:
        is_selected = ui["selected"] == recipe.id
        title: list[ft.Control] = [
            ft.Text(recipe.label, size=tokens.FONT_MD, weight=ft.FontWeight.W_600),
        ]
        if recommended and recipe.id == recommended:
            title.append(_badge("Recommended"))
        if recipe.source == "user":
            title.append(_badge("Custom"))
        menu = None
        if recipe.source == "user":
            menu = ft.PopupMenuButton(
                icon=ft.Icons.MORE_VERT_ROUNDED,
                icon_size=tokens.ICON_SM,
                tooltip="Edit or delete this desktop",
                items=[
                    ft.PopupMenuItem(
                        icon=ft.Icons.EDIT_ROUNDED,
                        content=ft.Text("Edit", size=tokens.FONT_XS),
                        on_click=lambda _e, item=recipe: _open_custom(recipe=item),
                    ),
                    ft.PopupMenuItem(
                        icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                        content=ft.Text("Delete", size=tokens.FONT_XS),
                        on_click=lambda _e, item=recipe: _delete_recipe(item),
                    ),
                ],
            )
        title_row: list[ft.Control] = [*title]
        if menu is not None:
            # No expand/spacer here: this Row wraps, and a flexible child in a
            # Wrap is the Flutter WrapParentData crash.
            title_row.append(menu)
        note = _note(recipe)
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Row(title_row, spacing=tokens.SPACE_SM, wrap=True),
                    ft.Text(
                        recipe.description,
                        size=tokens.FONT_XS,
                        color=theme.text_dim(),
                    ),
                    ft.Text(
                        _size_text(recipe, ui["sizes"], recipe.id in ui["calculating"]),
                        size=tokens.FONT_XXS,
                        color=theme.text_dim(),
                    ),
                    *(
                        [ft.Text(note, size=tokens.FONT_XXS, color=theme.text_dim())]
                        if note
                        else []
                    ),
                ],
                spacing=tokens.SPACE_XXS,
                tight=True,
            ),
            padding=tokens.SPACE_SM,
            border_radius=tokens.RADIUS_MD,
            border=ft.Border.all(
                2 if is_selected else tokens.HAIRLINE,
                theme.primary() if is_selected else theme.glass_border(),
            ),
            bgcolor=(
                ft.Colors.with_opacity(tokens.OPACITY_TINT, theme.primary())
                if is_selected
                else None
            ),
            on_click=lambda _e, item=recipe: _select(item),
        )

    rows = ft.Column(spacing=tokens.SPACE_XS, tight=True)
    advanced = ft.Column(spacing=tokens.SPACE_XS, tight=True)
    install_btn = ft.FilledButton("Install", on_click=lambda _e: _install())
    header = ft.Text(
        _header_text(recommended, pm),
        size=tokens.FONT_XXS,
        color=theme.text_dim(),
    )

    def _refresh_later() -> None:
        async def _do() -> None:
            _refresh()

        page.run_task(_do)

    def _script_changed(recipe, value: str) -> None:
        async def _do() -> None:
            ui["scripts"][recipe.id] = value
            install_btn.disabled = not _can_install(recipe)
            try:
                install_btn.update()
            except RuntimeError:
                pass

        page.run_task(_do)

    def _refresh() -> None:
        rows.controls = [_row(item) for item in recipes]
        recipe = _recipe(ui["selected"])
        if recipe is None:
            ui["selected"] = recommended or fallback
            recipe = _recipe(ui["selected"])
        install_btn.text = "Register" if recipe and recipe.install_mode == "register" else "Install"
        install_btn.disabled = not _can_install(recipe)
        advanced.controls = []
        if recipe is not None and (recipe.source != "user" or recipe.install_mode == "script"):
            script_field = house_field(
                label="Commands that will run",
                hint="Edit the exact script; it runs as root inside the container.",
                value=_script(recipe),
                multiline=True,
                min_lines=6,
                max_lines=12,
                text_size=tokens.FONT_XXS,
                on_change=lambda e, item=recipe: _script_changed(item, e.control.value),
            )
            advanced.controls.append(
                ft.ExpansionTile(
                    title=ft.Text(
                        "Show and edit the exact commands",
                        size=tokens.FONT_XS,
                        weight=ft.FontWeight.W_600,
                    ),
                    subtitle=ft.Text(
                        "The script is the whole install. Leave it unchanged to use the recipe.",
                        size=tokens.FONT_XXS,
                        color=theme.text_dim(),
                    ),
                    expanded=False,
                    controls=[
                        script_field,
                        ft.Row(
                            [
                                ft.TextButton(
                                    "Reset to the recipe command",
                                    on_click=lambda _e, item=recipe: _reset_script(
                                        item, script_field
                                    ),
                                ),
                                *(
                                    [
                                        ft.TextButton(
                                            "Calculate exact size",
                                            icon=ft.Icons.CALCULATE,
                                            on_click=lambda _e, item=recipe: _calculate(item),
                                        )
                                    ]
                                    if recipe.source != "user"
                                    else []
                                ),
                            ],
                            wrap=True,
                            spacing=tokens.SPACE_XS,
                        ),
                    ],
                )
            )
        try:
            rows.update()
            advanced.update()
            install_btn.update()
        except RuntimeError:
            pass

    def _auto_size(recipe=None) -> None:
        """Show the real size for this container, not a first-install estimate."""
        recipe = recipe or _recipe(ui["selected"])
        if recipe is None or recipe.source == "user" or not state.online:
            return
        if recipe.id in ui["sizes"] or recipe.id in ui["calculating"]:
            return
        ui["calculating"].add(recipe.id)
        _refresh()

        async def _do() -> None:
            try:
                result = await methods.estimate_desktop_size(container, recipe.id)
            except Exception:
                result = None
            ui["calculating"].discard(recipe.id)
            if result:
                ui["sizes"][recipe.id] = result
            _refresh()

        page.run_task(_do)

    def _calculate(recipe) -> None:
        async def _do() -> None:
            result = await methods.estimate_desktop_size(container, recipe.id)
            if not result:
                methods.show_snack("could not calculate the size; using the estimate")
                return
            ui["sizes"][recipe.id] = result
            _refresh()

        page.run_task(_do)

    def _reset_script(recipe, field: ft.TextField) -> None:
        async def _do() -> None:
            ui["scripts"][recipe.id] = _default_script(recipe)
            field.value = ui["scripts"][recipe.id]
            try:
                field.update()
                install_btn.disabled = not _can_install(recipe)
                install_btn.update()
            except RuntimeError:
                pass

        page.run_task(_do)

    def _select(recipe) -> None:
        ui["selected"] = recipe.id
        _script(recipe)
        _refresh_later()
        _auto_size(recipe)

    def _install() -> None:
        recipe = _recipe(ui["selected"])
        if recipe is None:
            return
        page.pop_dialog()
        if recipe.install_mode == "register":
            page.run_task(methods.register_desktop, container, _user_recipe(recipe.id) or {})
            return
        page.run_task(methods.install_desktop, container, recipe.id, _script(recipe))

    def _open_custom(_e=None, recipe=None) -> None:
        page.pop_dialog()
        from components.desktop_custom import show_custom_desktop_dialog

        data = _user_recipe(recipe.id) if recipe is not None and recipe.source == "user" else None
        show_custom_desktop_dialog(page, methods, container, data)

    def _delete_recipe(recipe) -> None:
        def _confirm(_e) -> None:
            async def _do() -> None:
                page.pop_dialog()
                await methods.delete_desktop_recipe(recipe.id)
                recipes[:] = _recipes()
                if ui["selected"] == recipe.id:
                    ui["selected"] = recommended or fallback
                _refresh()

            page.run_task(_do)

        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text(f"Delete {recipe.label}?"),
                content=ft.Text(
                    "The desktop stays installed in the container; only this saved "
                    "start command is removed.",
                    size=tokens.FONT_XS,
                    color=theme.text_dim(),
                ),
                actions=[
                    ft.TextButton("Cancel", on_click=lambda _e: page.pop_dialog()),
                    ft.FilledButton("Delete", on_click=_confirm),
                ],
            )
        )

    body = ft.Column(
        controls=[
            header,
            ft.Text(
                "You can install both; the second desktop reuses shared packages.",
                size=tokens.FONT_XXS,
                color=theme.text_dim(),
            ),
            rows,
            advanced,
            ft.Row(
                [
                    ft.TextButton(
                        "Use another desktop…",
                        icon=ft.Icons.ADD_ROUNDED,
                        on_click=_open_custom,
                    )
                ],
                alignment=ft.MainAxisAlignment.START,
            ),
        ],
        spacing=tokens.SPACE_SM,
        tight=True,
        scroll=ft.ScrollMode.AUTO,
        width=_sheet_width(page),
        height=_dialog_height(page),
    )
    dialog = ft.AlertDialog(
        title=ft.Text(f"Desktop in {container}", size=tokens.FONT_LG, weight=ft.FontWeight.BOLD),
        content=body,
        actions=[
            ft.TextButton("Cancel", on_click=lambda _e: page.pop_dialog()),
            install_btn,
        ],
    )
    _refresh()
    page.show_dialog(dialog)
    _auto_size()

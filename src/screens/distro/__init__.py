"""DistroView — home: install, containers, search. Sections live in sections.py."""

from __future__ import annotations

import flet as ft

from components import card, empty_state, pill_dropdown, probe_banner, section_header
from components.banner_ad import insert_periodic, pooled_banner_ad
from components.brand_hero import build_brand_hero
from components.ui import house_field, search_field
from core import layout, theme, tokens
from core.constants import (
    AD_SLOT_CONTAINERS,
    AD_SLOT_INSTALL_LIST,
    AD_SLOT_SEARCH_EMPTY,
    SEARCH_LIMIT_DEFAULT,
)
from core.state import state
from screens.container_card import build_container_card
from services import proot_service
from state.controller_ctx import ControllerMethodsCtx

from . import sections


@ft.component
def DistroView() -> ft.Control:
    st, _ = ft.use_state(state)
    methods = ft.use_context(ControllerMethodsCtx)
    page = ft.context.page
    query, set_query = ft.use_state("")
    name, set_name = ft.use_state("")
    arch_choice, set_arch_choice = ft.use_state("host")
    insecure, set_insecure = ft.use_state(False)
    search_limit, set_search_limit = ft.use_state("25")
    mode, set_mode = ft.use_state("install")  # "install" | "search"

    _ARCH_CHOICES = proot_service.arch_choices()

    is_narrow = layout.is_mobile_layout(page)

    def _set_linux_user(_e=None) -> None:
        from screens.settings.dialogs import open_linux_user

        open_linux_user(page, methods)

    def _consent_install(target_ref: str | None = None, target_name: str | None = None) -> None:
        image = (target_ref or query).strip()
        if not image or st.installing:
            return
        container_tag = (target_name or name or "").strip()
        arch_sel = "" if arch_choice == "host" else arch_choice
        extras = []
        if arch_sel:
            extras.append(f"arch {arch_sel}")
        if insecure:
            extras.append("insecure registry allowed")
        note = (" · " + ", ".join(extras)) if extras else ""

        def _confirm(_e) -> None:
            page.pop_dialog()
            page.run_task(
                methods.install_distro,
                image,
                container_tag,
                arch_sel,
                insecure,
            )
            from components.install_progress_modal import show_install_progress_modal

            show_install_progress_modal(page, container_tag or image)

        page.show_dialog(
            ft.AlertDialog(
                title=ft.Text(f"Install {image}", size=tokens.FONT_LG, weight=ft.FontWeight.BOLD),
                content=ft.Text(
                    "Downloads official rootfs layers into private storage. "
                    "The download starts only after you tap Install." + note,
                    size=tokens.FONT_XS,
                    color=theme.text_dim(),
                ),
                actions=[
                    ft.TextButton("Cancel", on_click=lambda _e: page.pop_dialog()),
                    ft.FilledButton(
                        "Download & Install",
                        on_click=_confirm,
                        style=ft.ButtonStyle(
                            shape=ft.RoundedRectangleBorder(radius=tokens.RADIUS_PILL),
                        ),
                    ),
                ],
            )
        )

    async def _on_paste(_e=None) -> None:
        clipboard = getattr(page, "clipboard", None)
        if clipboard is not None:
            pasted = await clipboard.get()
            if pasted and isinstance(pasted, str):
                set_query(pasted.strip())

    def _on_search(_e=None) -> None:
        q = query.strip()
        if not q:
            return
        try:
            # No ceiling: the limit is passed straight to the Docker Hub API.
            limit = max(1, int(search_limit or SEARCH_LIMIT_DEFAULT))
        except ValueError:
            limit = SEARCH_LIMIT_DEFAULT
        if ":" in q:
            _consent_install(q)
        else:
            page.run_task(methods.search_distro, q, limit)

    def _distro_tile(label: str, ref: str, name: str = "") -> ft.Container:
        # The container name is upstream derive_alias(ref): last path component, tag stripped; generic aliases get an explicit name.
        alias = name or ref.strip().split("@")[0].split(":")[0].rsplit("/", 1)[-1]
        installed_names = {r.get("name", "") for r in (st.containers or [])}
        already = alias in installed_names

        def _action(_e, r=ref) -> None:
            if already:
                page.run_task(methods.open_session, alias)
            else:
                _consent_install(r, name or ref)

        return card(
            ft.Row(
                controls=[
                    ft.Container(
                        content=ft.Icon(
                            ft.Icons.TERMINAL_ROUNDED if already else ft.Icons.APPS_ROUNDED,
                            size=tokens.ICON_MD,
                            color=theme.primary(),
                        ),
                        width=tokens.CONTROL_LG,
                        height=tokens.CONTROL_LG,
                        border_radius=tokens.RADIUS_SM,
                        bgcolor=ft.Colors.with_opacity(tokens.OPACITY_TINT, theme.primary()),
                        alignment=ft.Alignment.CENTER,
                    ),
                    ft.Text(
                        label,
                        size=tokens.FONT_MD,
                        weight=ft.FontWeight.W_600,
                        color=theme.text(),
                        expand=True,
                    ),
                    ft.FilledButton(
                        "Open" if already else "Install",
                        icon=ft.Icons.TERMINAL_ROUNDED if already else None,
                        on_click=_action,
                        height=tokens.CONTROL_SM,
                        style=ft.ButtonStyle(
                            shape=ft.RoundedRectangleBorder(radius=tokens.RADIUS_PILL),
                        ),
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=tokens.SPACE_SM,
            ),
            padding=tokens.SPACE_SM,
        )

    # One SearchBar with an Install | Search swap; trailing controls swap with the mode.
    limit_dropdown = pill_dropdown(
        "Limit",
        ft.Icons.FILTER_ALT_ROUNDED,
        [str(n) for n in (25, 50, 100)],
        search_limit if search_limit in ("25", "50", "100") else str(SEARCH_LIMIT_DEFAULT),
        set_search_limit,
        tooltip="Max results (limit), up to Docker Hub page size",
    )
    insecure_switch = ft.IconButton(
        icon=ft.Icons.SHIELD_ROUNDED if insecure else ft.Icons.SHIELD_OUTLINED,
        icon_size=tokens.ICON_SM,
        icon_color=theme.warn() if insecure else theme.text_dim(),
        tooltip="Allow insecure registry (--allow-insecure): ON"
        if insecure
        else "Allow insecure registry (--allow-insecure)",
        on_click=lambda _e: set_insecure(not insecure),
    )

    def _mode_pill(value: str, label: str, icon: ft.IconData) -> ft.Container:
        """One pill of the Install/Search swap."""
        active = mode == value
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Icon(
                        icon,
                        size=tokens.ICON_SM,
                        color=theme.WHITE if active else theme.text_dim(),
                    ),
                    ft.Text(
                        label,
                        size=tokens.FONT_SM,
                        weight=ft.FontWeight.BOLD,
                        color=theme.WHITE if active else theme.text_dim(),
                    ),
                ],
                spacing=tokens.SPACE_XS,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            bgcolor=theme.primary() if active else theme.TRANSPARENT,
            border_radius=tokens.RADIUS_SM,
            padding=ft.Padding(tokens.SPACE_MD, tokens.SPACE_XS, tokens.SPACE_MD, tokens.SPACE_XS),
            ink=True,
            expand=True,
            alignment=ft.Alignment.CENTER,
            on_click=lambda _e, v=value: set_mode(v),
        )

    mode_swap = ft.Container(
        alignment=ft.Alignment.CENTER,
        content=ft.Container(
            border=ft.Border.all(
                tokens.HAIRLINE, ft.Colors.with_opacity(tokens.OPACITY_MEDIUM, theme.text())
            ),
            border_radius=tokens.RADIUS_SM,
            padding=ft.Padding.all(tokens.SPACE_XXS),
            content=ft.Row(
                controls=[
                    _mode_pill("install", "Install", ft.Icons.DOWNLOAD_ROUNDED),
                    _mode_pill("search", "Search", ft.Icons.SEARCH_ROUNDED),
                ],
                spacing=tokens.SPACE_XS,
            ),
        ),
    )
    main_bar = ft.Container(
        alignment=ft.Alignment.CENTER,
        content=search_field(
            hint=(
                "docker image ref (e.g. debian)"
                if mode == "install"
                else "search Docker Hub (e.g. archlinux)"
            ),
            value=query,
            # No leading icon: the action icon at the end is the mode.
            trailing=[
                insecure_switch if mode == "install" else limit_dropdown,
                ft.IconButton(
                    icon=ft.Icons.CONTENT_PASTE_ROUNDED,
                    icon_size=tokens.ICON_SM,
                    tooltip="Paste from clipboard",
                    on_click=lambda _e: page.run_task(_on_paste),
                ),
                ft.IconButton(
                    icon=ft.Icons.DOWNLOAD_ROUNDED
                    if mode == "install"
                    else ft.Icons.SEARCH_ROUNDED,
                    icon_size=tokens.ICON_MD,
                    icon_color=theme.primary(),
                    tooltip="Install" if mode == "install" else "Search",
                    on_click=lambda _e: _consent_install() if mode == "install" else _on_search(),
                ),
            ],
            on_submit=lambda _e: _consent_install() if mode == "install" else _on_search(),
            on_change=lambda e: set_query(e.control.value),
        ),
        expand=True,
        padding=ft.Padding(tokens.SPACE_MD, tokens.SPACE_XS, tokens.SPACE_SM, tokens.SPACE_XS),
    )

    # Certified distros: bare names and refs; Docker Hub resolves the current latest on Install.
    _POPULAR_DISTROS = (
        ("Alpine", "alpine"),
        ("Debian", "debian"),
        ("openSUSE Tumbleweed", "opensuse/tumbleweed", "tumbleweed"),
        ("openSUSE Leap", "opensuse/leap", "leap"),
        ("Manjaro", "manjarolinux/base", "manjaro"),
        ("Kali", "kalilinux/kali-rolling"),
        ("Fedora", "fedora"),
        ("Void (glibc)", "ghcr.io/void-linux/void-glibc", "void-glibc"),
        ("Void (musl)", "ghcr.io/void-linux/void-musl", "void-musl"),
        ("Ubuntu", "ubuntu"),
    )

    # Containers first, then one banner, then the install/search area.
    controls: list[ft.Control] = [
        build_brand_hero("Linux on Android, no root"),
    ]
    if not st.probe_passed:
        controls.append(probe_banner(st.probe_summary))

    from components.install_progress_modal import build_active_install_banner

    active_banner = build_active_install_banner(page)
    if active_banner:
        controls.append(active_banner)

    from components.install_jobs_ui import build_jobs_section

    jobs_section = build_jobs_section(page, methods, st)
    if jobs_section:
        controls.append(jobs_section)

    controls.append(section_header("Containers"))
    if st.containers:
        controls.extend(
            build_container_card(row, page, methods, is_narrow) for row in st.containers
        )
    else:
        controls.append(
            empty_state(
                "No containers yet",
                "Install any Docker image to begin.",
                icon=ft.Icons.INVENTORY_2_OUTLINED,
            )
        )
    if st.containers and not st.default_username:
        controls.append(
            ft.Container(
                content=ft.Row(
                    controls=[
                        ft.Icon(
                            ft.Icons.PERSON_ADD_ROUNDED,
                            size=tokens.ICON_MD,
                            color=theme.primary(),
                        ),
                        ft.Column(
                            controls=[
                                ft.Text(
                                    "Run desktop apps as a normal user",
                                    size=tokens.FONT_SM,
                                    weight=ft.FontWeight.W_600,
                                    color=theme.text(),
                                ),
                                ft.Text(
                                    "Set a Linux username once; new containers create it "
                                    "with sudo. Existing containers can create it from their card.",
                                    size=tokens.FONT_XXS,
                                    color=theme.text_dim(),
                                ),
                            ],
                            spacing=tokens.SPACE_XXS,
                            tight=True,
                            expand=True,
                        ),
                        ft.TextButton("Set up", on_click=_set_linux_user),
                    ],
                    spacing=tokens.SPACE_SM,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=tokens.SPACE_SM,
                border_radius=tokens.RADIUS_MD,
                bgcolor=ft.Colors.with_opacity(tokens.OPACITY_LIGHT, theme.primary()),
            )
        )
    if st.data_note:
        controls.append(
            ft.Text(st.data_note, size=tokens.FONT_XS, color=theme.warn(), selectable=True)
        )
    # One banner between the container list and the install area.
    controls.append(pooled_banner_ad(AD_SLOT_CONTAINERS, page))

    # Install options row: one scrollable horizontal track, compact controls.
    install_options = ft.Container(
        visible=mode == "install",  # arch + name apply to installs only
        content=ft.Row(
            controls=[
                pill_dropdown(
                    "Arch (-a)",
                    ft.Icons.MEMORY_ROUNDED,
                    list(_ARCH_CHOICES),
                    arch_choice,
                    set_arch_choice,
                    tooltip="Target CPU architecture (-a/--architecture; default: host)",
                    labels={"host": f"host ({proot_service.host_arch()})"},
                ),
                house_field(
                    hint="container name (-n, optional)",
                    value=name,
                    on_change=lambda e: set_name(e.control.value),
                    height=tokens.CONTROL_SM,
                    text_size=tokens.FONT_XS,
                    width=tokens.FIELD_NAME_WIDTH,
                    tooltip="Custom container name (-n); blank = derived from the image",
                ),
            ],
            wrap=False,
            scroll=ft.ScrollMode.AUTO,
            alignment=ft.MainAxisAlignment.START,
            spacing=tokens.SPACE_SM,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        padding=ft.Padding(tokens.SPACE_LG, tokens.SPACE_XS, tokens.SPACE_LG, 0),
    )

    controls.append(section_header("Install" if mode == "install" else "Search Docker Hub"))
    controls.append(mode_swap)
    controls.append(main_bar)
    controls.append(install_options)
    if mode == "install":
        controls.append(
            ft.Text(
                "Host runs at full speed; other architectures use an emulator and may be slower.",
                size=tokens.FONT_XXS,
                color=theme.text_dim(),
            )
        )
        controls.extend(_distro_tile(*item) for item in _POPULAR_DISTROS)
        # One banner after the certified-distro list.
        controls.append(pooled_banner_ad(AD_SLOT_INSTALL_LIST, page))

    if mode == "install" and (st.installing or st.busy_note):
        progress = (
            f"installing {st.installing}: {st.install_stage}" if st.installing else st.busy_note
        )
        controls.append(ft.Text(progress, size=tokens.FONT_SM, color=theme.accent()))

    # Search status and results sit directly under the search bar.
    if st.search_status:
        controls.append(ft.Text(st.search_status, size=tokens.FONT_XS, color=theme.text_dim()))
    result_cards = sections.build_search_results(st, _consent_install)
    result_cards = insert_periodic(result_cards, "search", page=page)
    if result_cards:
        controls.extend(result_cards)
    elif mode == "search":
        # Empty search keeps one sticky banner.
        controls.append(pooled_banner_ad(AD_SLOT_SEARCH_EMPTY, page))

    # Banners live between sections only, never after the last.
    controls.append(ft.Container(height=tokens.NAV_BAR_CLEARANCE))

    return ft.Column(
        controls=controls, spacing=tokens.SPACE_SM, expand=True, scroll=ft.ScrollMode.AUTO
    )

"""Desktop scope: XFCE and LXQt only, data-driven recommendation, custom registration."""

from __future__ import annotations

import asyncio
import re
from pathlib import Path

from core.state import state
from services import desktop_catalog

ROOT = Path(__file__).resolve().parents[1]


def test_xfce_is_recommended_where_it_can_run_and_lxqt_on_alpine():
    from components.desktop_install import _header_text, _recommended

    assert _recommended("apt-get") == "xfce"
    assert _recommended("apk") == "lxqt"
    assert _recommended(None) is None
    assert "LXQt is the lighter option" in _header_text("xfce", "apt-get")
    assert "XFCE cannot start under proot here" in _header_text("lxqt", "apk")
    assert "RAM unknown" not in (ROOT / "src/components/desktop_install.py").read_text(
        encoding="utf-8"
    )


def test_alpine_offers_lxqt_only(monkeypatch):
    from components.desktop_install import _recipes

    monkeypatch.setattr(state, "desktop_recipes", [])
    assert [recipe.id for recipe in _recipes("apk")] == ["lxqt"]
    assert [recipe.id for recipe in _recipes("apt-get")] == ["xfce", "lxqt"]


def test_builtins_are_exactly_xfce_and_lxqt():
    assert tuple(recipe.id for recipe in desktop_catalog.BUILTIN_RECIPES) == ("xfce", "lxqt")
    assert "mate" not in desktop_catalog.BY_ID
    assert "kde" not in desktop_catalog.BY_ID


def test_size_text_shows_the_real_incremental_download():
    from components.desktop_install import _size_text

    recipe = desktop_catalog.BY_ID["xfce"]
    estimate = _size_text(recipe, {})
    assert "estimate" in estimate and "shared packages are reused" in estimate
    zero = _size_text(recipe, {recipe.id: {"download_mb": 0, "installed_mb": 0}})
    assert "no new download" in zero
    exact = _size_text(recipe, {recipe.id: {"download_mb": 12, "installed_mb": 40}})
    assert "exact for this container" in exact and "12 MB" in exact


def test_custom_detect_path_is_real(tmp_path):
    rootfs = tmp_path / "rootfs"
    (rootfs / "usr" / "bin").mkdir(parents=True)
    (rootfs / "usr" / "bin" / "i3").write_text("", encoding="utf-8")
    recipes = [
        {
            "id": "user-i3",
            "label": "i3",
            "start_command": "i3",
            "detect_path": "usr/bin/i3",
            "install_mode": "register",
        },
        {
            "id": "user-gone",
            "label": "Gone",
            "start_command": "gone",
            "detect_path": "usr/bin/gone",
            "install_mode": "register",
        },
    ]
    found = desktop_catalog.detect_user_recipe(rootfs, recipes)
    assert found is not None
    assert found.id == "user-i3"
    assert desktop_catalog.detect_user_recipe(rootfs, []) is None


def test_registered_custom_desktop_overlays_as_installed(monkeypatch, tmp_path):
    """The Home card must flip to Open desktop after a register-only recipe."""
    from controller_actions import desktop_actions as actions_mod
    from controller_actions.desktop_actions import DesktopActionsMixin

    class Ctl(DesktopActionsMixin):
        prefs = None

        def show_snack(self, _message: str) -> None:
            return None

        def _display_caps(self, container: str) -> dict:
            return (state.display_support or {}).get(container) or {}

    ctl = Ctl()
    state.desktop_recipes = [
        {
            "id": "user-i3",
            "label": "i3",
            "start_command": "i3",
            "install_script": "",
            "detect_path": "",
            "install_mode": "register",
            "source": "user",
        }
    ]
    state.desktop_selection = {"debian": "user-i3"}
    state.display_support = {"debian": {"has_desktop": False}}
    monkeypatch.setattr(actions_mod.proot_service, "container_rootfs", lambda _c: tmp_path)

    try:
        recipe = ctl.desktop_recipe("debian")
        assert recipe is not None and recipe.start_command == "i3"
        caps = ctl._overlay_desktop_selection("debian", {"has_desktop": False})
        assert caps["has_desktop"] is True
        assert caps["desktop"] == "i3"
        assert caps["starter"] == "i3"

        # The optional detect path recognizes it even without a selection.
        state.desktop_selection = {}
        (tmp_path / "usr" / "bin").mkdir(parents=True)
        (tmp_path / "usr" / "bin" / "i3").write_text("", encoding="utf-8")
        state.desktop_recipes[0]["detect_path"] = "usr/bin/i3"
        detected = ctl.desktop_recipe("debian")
        assert detected is not None and detected.id == "user-i3"
    finally:
        state.desktop_recipes = []
        state.desktop_selection = {}
        state.display_support = {}


def test_product_sources_have_no_kde_mate_or_min_ram_warning():
    for path in sorted((ROOT / "src").rglob("*.py")):
        source = path.read_text(encoding="utf-8")
        assert not re.search(r"\bKDE\b", source), path
        assert not re.search(r"\bMATE\b", source), path
        assert "min_ram_mb" not in source, path
        assert "Needs about" not in source, path
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert not re.search(r"\bKDE\b", readme)
    assert not re.search(r"\bMATE\b", readme)
    changelog = (ROOT / "src" / "core" / "changelog.py").read_text(encoding="utf-8")
    assert not re.search(r"\bKDE\b", changelog)
    assert not re.search(r"\bMATE\b", changelog)


def test_custom_recipe_needs_only_a_start_command():
    from controller_actions.desktop_actions import DesktopActionsMixin

    class Ctl(DesktopActionsMixin):
        prefs = None

        def show_snack(self, _message: str) -> None:
            return None

    ctl = Ctl()
    try:
        recipe_id = asyncio.run(ctl.save_desktop_recipe({"start_command": "i3"}))
        assert recipe_id == "user-i3"
        assert state.desktop_recipes[0]["label"] == "i3"
        assert state.desktop_recipes[0]["install_mode"] == "register"
    finally:
        state.desktop_recipes = []


def test_chooser_and_custom_dialog_construct():
    """The old sheet imported a nonexistent `services.provision` and only
    failed when the user opened it. Construct both dialogs offline."""
    import types

    from components.desktop_custom import show_custom_desktop_dialog
    from components.desktop_install import show_desktop_install_sheet

    class Page:
        width = 900
        height = 800
        platform = types.SimpleNamespace(is_mobile=lambda: False)

        def __init__(self):
            self.dialogs = []

        def show_dialog(self, dialog):
            self.dialogs.append(dialog)

        def pop_dialog(self):
            return self.dialogs.pop() if self.dialogs else None

        def run_task(self, *_args, **_kwargs):
            return None

    class Methods:
        def show_snack(self, _message):
            return None

        async def register_desktop(self, *_args):
            return None

        async def install_desktop(self, *_args):
            return None

        async def save_desktop_recipe(self, *_args):
            return "user-i3"

        async def delete_desktop_recipe(self, *_args):
            return None

        async def estimate_desktop_size(self, *_args):
            return None

        async def open_session(self, *_args):
            return None

    page = Page()
    show_desktop_install_sheet(
        page, Methods(), "debian", {"os": {"distro_id": "debian"}, "pm": "apt-get"}
    )
    assert len(page.dialogs) == 1
    show_custom_desktop_dialog(page, Methods(), "debian")
    assert len(page.dialogs) == 2


def test_deleting_a_custom_recipe_clears_its_selection_and_probe(monkeypatch):
    from controller_actions.desktop_actions import DesktopActionsMixin

    class Ctl(DesktopActionsMixin):
        prefs = None

        def show_snack(self, _message: str) -> None:
            return None

        def _display_caps(self, container: str) -> dict:
            return (state.display_support or {}).get(container) or {}

    ctl = Ctl()
    state.desktop_recipes = [
        {
            "id": "user-i3",
            "label": "i3",
            "start_command": "i3",
            "install_script": "",
            "detect_path": "",
            "install_mode": "register",
            "source": "user",
        }
    ]
    state.desktop_selection = {"debian": "user-i3", "alpine": "xfce"}
    state.display_support = {"debian": {"has_desktop": True}, "alpine": {}}

    dropped: list[str] = []
    monkeypatch.setattr(
        "controller_actions.desktop_actions.probe_cache.drop",
        lambda kind, container: dropped.append(f"{kind}:{container}"),
    )

    try:
        asyncio.run(ctl.delete_desktop_recipe("user-i3"))
        assert state.desktop_recipes == []
        assert state.desktop_selection == {"alpine": "xfce"}
        assert "debian" not in state.display_support
        assert dropped == ["caps:debian"]
    finally:
        state.desktop_recipes = []
        state.desktop_selection = {}
        state.display_support = {}

"""Brand navy and the Manual display feature name."""

from __future__ import annotations

from pathlib import Path

from core import theme

ROOT = Path(__file__).resolve().parents[1]


def test_light_primary_matches_the_icon_navy():
    assert theme.AppColors.LIGHT_PRIMARY == "#001761"
    assert theme.AppColors.LIGHT_ACCENT == "#001761"
    assert "#001761" in (ROOT / "src" / "assets" / "icon.svg").read_text(encoding="utf-8")


def test_dark_primary_is_the_lifted_brand_navy():
    assert theme.AppColors.DARK_PRIMARY == "#4067E7"
    assert theme.AppColors.DARK_PRIMARY != theme.AppColors.ACCENT


def test_manual_display_copy_is_used_everywhere():
    sources = (
        "src/screens/container_card.py",
        "src/screens/display_view.py",
        "src/screens/display_rows.py",
        "src/screens/display_sheets/launcher_sheet.py",
        "src/screens/display_sheets/common.py",
        "src/screens/display_apps_section.py",
        "src/screens/help/__init__.py",
        "README.md",
        "docs/architecture.md",
    )
    for name in sources:
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "Manual display" in text, name
        assert "App window" not in text, name
        assert "Single app" not in text, name

"""Brand navy and the two Single app button labels."""

from __future__ import annotations

from pathlib import Path

from core import theme

ROOT = Path(__file__).resolve().parents[1]


def test_light_primary_matches_the_icon_navy():
    assert theme.AppColors.LIGHT_PRIMARY == "#001761"
    assert theme.AppColors.LIGHT_ACCENT == "#001761"
    assert "#001761" in (ROOT / "src" / "assets" / "icon.svg").read_text(encoding="utf-8")


def test_only_the_home_and_display_buttons_say_single_app():
    card = (ROOT / "src/screens/container_card.py").read_text(encoding="utf-8")
    display = (ROOT / "src/screens/display_view.py").read_text(encoding="utf-8")
    sheet = (ROOT / "src/screens/display_sheets/launcher_sheet.py").read_text(encoding="utf-8")
    assert card.count('"Single app"') == 1
    assert '"Single app"' in display
    assert 'f"App window: {container}"' in sheet

"""README landing-page assets and copy guards."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"


def test_every_readme_screenshot_exists_and_the_set_is_bounded():
    text = README.read_text(encoding="utf-8")
    refs = sorted(set(re.findall(r"screenshots/[A-Za-z0-9_.-]+\.png", text)))
    assert refs, "README has no screenshots"
    assert len(refs) <= 12
    for ref in refs:
        assert (ROOT / ref).is_file(), ref


def test_readme_has_the_product_and_keywords_above_the_fold():
    text = README.read_text(encoding="utf-8")
    head = text[:2000].lower()
    assert "proot distro x11" in head
    for keyword in ("linux on android", "no root", "x11 desktop", "termux"):
        assert keyword in head, keyword


def test_readme_uses_no_em_dashes():
    text = README.read_text(encoding="utf-8")
    assert "\u2014" not in text and "\u2013" not in text


def test_settings_put_a_banner_between_appearance_and_display():
    source = (ROOT / "src" / "screens" / "settings" / "__init__.py").read_text(encoding="utf-8")
    appearance = source.index("appearance_card,")
    banner = source.index("pooled_banner_ad(AD_SLOT_SETTINGS_APPEARANCE")
    display = source.index("experience_card,")
    assert appearance < banner < display


def test_environment_dialog_shows_the_builtin_variables():
    source = (ROOT / "src" / "screens" / "settings" / "env_dialog.py").read_text(encoding="utf-8")
    assert "PROOT_COMPAT_ENV" in source
    assert "Built-in default" in source
    assert "Restore defaults" in source


def test_help_covers_the_native_x11_launch_topics():
    source = (ROOT / "src" / "screens" / "help" / "__init__.py").read_text(encoding="utf-8")
    for needle in (
        "install desktop xfce lxqt",
        "multiple displays",
        "Default environment",
        "closing it detaches",
    ):
        assert needle in source, needle
    assert "noVNC panel" not in source

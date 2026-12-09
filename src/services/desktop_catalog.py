"""Desktop recipes: exactly XFCE and LXQt, plus user-defined desktops.

Built-ins are data, not branches: a recipe carries its package list per family,
its start command and its detection paths. Anything else is a user recipe with
its own start command (and optionally an install script), so an unusual desktop
or an unknown distro is never a dead end.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class DesktopRecipe:
    id: str
    label: str
    description: str
    packages: dict[str, tuple[str, ...]]
    start_command: str
    detect_paths: tuple[str, ...]
    source: str = "builtin"
    install_mode: str = "managed"  # managed | script | register
    browser: dict[str, str] = field(default_factory=dict)
    download_mb: int = 0
    disk_mb: int = 0


XFCE = DesktopRecipe(
    id="xfce",
    label="XFCE",
    description="Fast, familiar and light. The best all-round desktop for a phone.",
    packages={
        "apt-get": (
            "xfce4",
            "xfce4-terminal",
            "thunar",
            "mousepad",
        ),
        "dnf": (
            "xfce4-session",
            "xfwm4",
            "xfce4-panel",
            "xfdesktop",
            "xfce4-settings",
            "xfce4-terminal",
            "Thunar",
            "xfce4-whiskermenu-plugin",
            "xfce4-appfinder",
            "mousepad",
        ),
        "pacman": ("xfce4", "xfce4-whiskermenu-plugin", "mousepad"),
        "apk": (
            "xfce4",
            "xfce4-session",
            "xfwm4",
            "xfce4-panel",
            "xfdesktop",
            "xfce4-settings",
            "xfce4-terminal",
            "mousepad",
            "gsettings-desktop-schemas",
        ),
        # The pattern plus its session/WM explicitly: a missing xfwm4 is the
        # openSUSE "no window manager" prompt after startxfce4.
        "zypper": (
            "patterns-xfce-xfce",
            "xfce4-session",
            "xfwm4",
            "xfce4-panel",
            "xfdesktop",
            "xfce4-settings",
            "xfce4-terminal",
            "Thunar",
            "mousepad",
        ),
        "xbps": (
            "xfce4-session",
            "xfce4-panel",
            "xfce4-settings",
            "xfconf",
            "xfdesktop",
            "xfwm4",
            "xfce4-appfinder",
            "xfce4-terminal",
            "xfce4-notifyd",
            "xfce4-whiskermenu-plugin",
            "Thunar",
            "tumbler",
            "mousepad",
        ),
    },
    start_command="startxfce4",
    detect_paths=("usr/bin/startxfce4",),
    browser={
        "apt-get": "firefox-esr",
        "dnf": "firefox",
        "pacman": "firefox",
        "apk": "firefox",
        "zypper": "MozillaFirefox",
        "xbps": "firefox",
    },
    download_mb=420,
    disk_mb=1400,
)

LXQT = DesktopRecipe(
    id="lxqt",
    label="LXQt",
    description="The lightest full desktop. A complete session with the fewest processes.",
    packages={
        "apt-get": ("lxqt-core", "openbox", "breeze-icon-theme", "qterminal", "pcmanfm-qt"),
        "dnf": (
            "lxqt-session",
            "lxqt-x11-session",
            "lxqt-panel",
            "lxqt-runner",
            "lxqt-config",
            "lxqt-notificationd",
            "lxqt-globalkeys",
            "lxqt-qtplugin",
            "lxqt-themes",
            "pcmanfm-qt",
            "qterminal",
            "featherpad",
            "openbox",
        ),
        "pacman": (
            "lxqt-session",
            "lxqt-panel",
            "lxqt-runner",
            "lxqt-config",
            "lxqt-globalkeys",
            "lxqt-notificationd",
            "lxqt-qtplugin",
            "lxqt-themes",
            "lxqt-menu-data",
            "lxqt-about",
            "pcmanfm-qt",
            "qterminal",
            "openbox",
            "obconf-qt",
            "breeze-icons",
        ),
        "apk": (
            "lxqt-session",
            "lxqt-panel",
            "lxqt-runner",
            "lxqt-config",
            "lxqt-globalkeys",
            "lxqt-notificationd",
            "lxqt-qtplugin",
            "lxqt-themes",
            "lxqt-menu-data",
            "lxqt-about",
            "pcmanfm-qt",
            "qterminal",
            "openbox",
            "obconf-qt",
            "breeze-icons",
            "gsettings-desktop-schemas",
        ),
        "zypper": (
            "patterns-lxqt-lxqt",
            "lxqt-session",
            "openbox",
            "qterminal",
            "pcmanfm-qt",
        ),
        "xbps": (
            "lxqt-session",
            "lxqt-panel",
            "lxqt-runner",
            "lxqt-config",
            "lxqt-globalkeys",
            "lxqt-notificationd",
            "lxqt-qtplugin",
            "lxqt-themes",
            "lxqt-menu-data",
            "lxqt-about",
            "pcmanfm-qt",
            "qterminal",
            "openbox",
            "obconf-qt",
            "breeze-icons",
        ),
    },
    start_command="startlxqt",
    detect_paths=("usr/bin/startlxqt",),
    browser={
        "apt-get": "firefox-esr",
        "dnf": "firefox",
        "pacman": "firefox",
        "apk": "firefox",
        "zypper": "MozillaFirefox",
        "xbps": "firefox",
    },
    download_mb=330,
    disk_mb=1800,
)

BUILTIN_RECIPES: tuple[DesktopRecipe, ...] = (XFCE, LXQT)
BY_ID = {recipe.id: recipe for recipe in BUILTIN_RECIPES}


def recommend_desktop(ram_mb: int | None) -> str:
    """The one recommendation: <= 4 GB LXQt, more than 4 GB XFCE.

    Returns "" when RAM is unknown, so the UI does not claim a recommendation
    it cannot support. Not a block: both desktops stay selectable.
    """
    if not ram_mb:
        return ""
    return "lxqt" if ram_mb <= 4096 else "xfce"


def from_user(data: dict) -> DesktopRecipe:
    """A user recipe as the same shape the display code consumes."""
    detect = str(data.get("detect_path") or "").strip().lstrip("/")
    script = str(data.get("install_script") or "").strip()
    return DesktopRecipe(
        id=str(data.get("id") or ""),
        label=str(data.get("label") or data.get("name") or "Custom desktop"),
        description=str(data.get("description") or "Registered by you"),
        packages={},
        start_command=str(data.get("start_command") or ""),
        detect_paths=(detect,) if detect else (),
        source="user",
        install_mode=str(data.get("install_mode") or ("script" if script else "register")),
        download_mb=int(data.get("download_mb") or 0),
        disk_mb=int(data.get("disk_mb") or 0),
    )


def detect_installed(rootfs: Path) -> list[str]:
    return [
        recipe.id
        for recipe in BUILTIN_RECIPES
        if any((rootfs / path).is_file() for path in recipe.detect_paths)
    ]


def detect_user_recipe(rootfs: Path, recipes: list[dict]) -> DesktopRecipe | None:
    """The first saved custom recipe whose optional detect path exists."""
    for item in recipes:
        if not isinstance(item, dict):
            continue
        detect = str(item.get("detect_path") or "").strip().lstrip("/")
        if detect and (rootfs / detect).is_file():
            try:
                return from_user(item)
            except TypeError, ValueError:
                continue
    return None


def available(recipe: DesktopRecipe, pm: str | None) -> bool:
    return bool(pm and pm in recipe.packages)


def recipes_for(pm: str | None) -> tuple[DesktopRecipe, ...]:
    """Every built-in, with availability decided by the caller."""
    return BUILTIN_RECIPES

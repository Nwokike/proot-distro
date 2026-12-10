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
    blocked_pms: tuple[str, ...] = ()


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
            "thunar",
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
    # Alpine's gdk-pixbuf routes PNG through glycin/bubblewrap, which proot
    # cannot sandbox; libwnck aborts XFCE. LXQt (Qt) is unaffected.
    blocked_pms=("apk",),
)

LXQT = DesktopRecipe(
    id="lxqt",
    label="LXQt",
    description="The lightest full desktop. A complete session with the fewest processes.",
    packages={
        "apt-get": (
            "lxqt-core",
            "lxqt-menu-data",
            "openbox",
            "breeze-icon-theme",
            "libqt5svg5",
            "libqt6svg6",
            "qterminal",
            "pcmanfm-qt",
        ),
        "dnf": (
            "lxqt-session",
            "lxqt-panel",
            "lxqt-runner",
            "lxqt-config",
            "lxqt-notificationd",
            "lxqt-globalkeys",
            "lxqt-qtplugin",
            "lxqt-themes",
            "lxqt-menu-data",
            "qt6-qtsvg",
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
            "qt6-svg",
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
            "qt6-qtsvg",
        ),
        "zypper": (
            "patterns-lxqt-lxqt",
            "lxqt-session",
            "lxqt-menu-data",
            "libQt6Svg6",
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
            "qt6-svg",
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


def blocked(recipe: DesktopRecipe, pm: str | None) -> bool:
    return bool(pm and pm in recipe.blocked_pms)


def available(recipe: DesktopRecipe, pm: str | None) -> bool:
    return bool(pm and pm in recipe.packages and not blocked(recipe, pm))


def recipes_for(pm: str | None) -> tuple[DesktopRecipe, ...]:
    """Every built-in, with availability decided by the caller."""
    return BUILTIN_RECIPES

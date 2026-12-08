"""Minimal desktop provisioning for a container (no X server in the guest).

The X server and audio already run in the app. Only the desktop session,
its window manager/panel, dbus and the icon/font/mime loaders are installed.
Package sets are the verified per-manager names from the old installer and
Andronix's desktop definitions, pruned to the desktop itself.
"""

from __future__ import annotations

import asyncio
import shlex

from services import session_service

_PM_BY_ID = {
    "alpine": "apk",
    "debian": "apt-get",
    "ubuntu": "apt-get",
    "linuxmint": "apt-get",
    "pop": "apt-get",
    "kali": "apt-get",
    "fedora": "dnf",
    "rhel": "dnf",
    "centos": "dnf",
    "rocky": "dnf",
    "alma": "dnf",
    "arch": "pacman",
    "manjaro": "pacman",
    "endeavouros": "pacman",
    "opensuse": "zypper",
    "sles": "zypper",
    "void": "xbps",
}

_BASE = {
    "apt-get": ["dbus-x11"],
    "apk": ["dbus", "dbus-x11"],
    "dnf": ["dbus-daemon", "dbus-tools"],
    "pacman": ["dbus"],
    "zypper": ["dbus-1-daemon"],
    "xbps": ["dbus"],
}

_EXTRAS = {
    "apt-get": [
        "adwaita-icon-theme",
        "shared-mime-info",
        "desktop-file-utils",
        "fontconfig",
        "fonts-dejavu-core",
        "librsvg2-common",
    ],
    "apk": [
        "adwaita-icon-theme",
        "gdk-pixbuf",
        "shared-mime-info",
        "desktop-file-utils",
        "font-dejavu",
        "librsvg",
    ],
    "dnf": [
        "adwaita-icon-theme",
        "shared-mime-info",
        "desktop-file-utils",
        "dejavu-sans-fonts",
        "librsvg2",
    ],
    "pacman": [
        "adwaita-icon-theme",
        "shared-mime-info",
        "desktop-file-utils",
        "ttf-dejavu",
        "librsvg",
    ],
    "zypper": [
        "adwaita-icon-theme",
        "shared-mime-info",
        "desktop-file-utils",
        "dejavu-fonts",
        "librsvg-2-2",
    ],
    "xbps": [
        "adwaita-icon-theme",
        "shared-mime-info",
        "desktop-file-utils",
        "dejavu-fonts-ttf",
        "librsvg",
    ],
}

_DESKTOPS: dict[str, dict[str, list[str]]] = {
    "xfce": {
        "apt-get": ["xfce4-session", "xfwm4", "xfce4-panel", "xfdesktop4", "xfce4-settings"],
        "apk": ["xfce4-session", "xfwm4", "xfce4-panel", "xfdesktop", "xfce4-settings"],
        "dnf": ["xfce4-session", "xfwm4", "xfce4-panel", "xfdesktop", "xfce4-settings"],
        "pacman": ["xfce4-session", "xfwm4", "xfce4-panel", "xfdesktop", "xfce4-settings"],
        "zypper": ["xfce4-session", "xfwm4", "xfce4-panel", "xfdesktop", "xfce4-settings"],
        "xbps": ["xfce4-session", "xfwm4", "xfce4-panel", "xfdesktop", "xfce4-settings"],
    },
    "lxqt": {
        "apt-get": ["lxqt-core", "openbox", "breeze-icon-theme"],
        "apk": ["lxqt-session", "lxqt-panel", "lxqt-runner", "lxqt-config", "openbox"],
        "dnf": ["lxqt-session", "lxqt-panel", "lxqt-runner", "lxqt-config", "openbox"],
        "pacman": ["lxqt-session", "lxqt-panel", "lxqt-runner", "lxqt-config", "openbox"],
        "zypper": ["patterns-lxqt-lxqt"],
        "xbps": ["lxqt-session", "lxqt-panel", "lxqt-runner", "lxqt-config", "openbox"],
    },
    "mate": {
        "apt-get": ["mate-desktop-environment-core"],
        "apk": [
            "mate-session-manager",
            "marco",
            "mate-panel",
            "caja",
            "mate-settings-daemon",
            "mate-control-center",
        ],
        "dnf": [
            "mate-session-manager",
            "marco",
            "mate-panel",
            "caja",
            "mate-settings-daemon",
            "mate-control-center",
        ],
        "pacman": [
            "mate-session-manager",
            "marco",
            "mate-panel",
            "caja",
            "mate-settings-daemon",
            "mate-control-center",
        ],
        "zypper": ["patterns-mate-mate"],
        "xbps": [
            "mate-session-manager",
            "marco",
            "mate-panel",
            "caja",
            "mate-settings-daemon",
            "mate-control-center",
        ],
    },
    "kde": {
        "apt-get": [
            "plasma-desktop",
            "kwin-x11",
            "systemsettings",
            "konsole",
            "breeze",
            "breeze-icon-theme",
            "kde-cli-tools",
        ],
    },
}

_UPDATE = {
    "apt-get": "apt-get update",
    "apk": "apk update",
    "dnf": "dnf -y makecache",
    "pacman": "pacman -Syu --noconfirm",
    "zypper": "zypper clean -a && zypper --non-interactive refresh",
    "xbps": "xbps-install -Syu xbps && xbps-install -Sy",
}

_INSTALL = {
    "apt-get": "DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends {packages}",
    "apk": "apk add --no-cache {packages}",
    "dnf": "dnf install -y {packages}",
    "pacman": "pacman -S --noconfirm --needed {packages}",
    "zypper": "zypper --non-interactive install {packages}",
    "xbps": "xbps-install -Sy {packages}",
}

_APT_RELIABILITY = """
printf '%s\\n' 'APT::Sandbox::User "root";' 'Acquire::Retries "3";' \\
  'DPkg::Lock::Timeout "60";' > /etc/apt/apt.conf.d/99-proot-x11.conf
DEBIAN_FRONTEND=noninteractive dpkg --configure -a >/dev/null 2>&1 || true
"""


def package_manager_for(caps: dict) -> str | None:
    os_info = caps.get("os") or {}
    for key in (os_info.get("distro_id"), *(os_info.get("distro_like") or "").split()):
        pm = _PM_BY_ID.get((key or "").strip().lower())
        if pm:
            return pm
    return None


def supported_desktops(caps: dict) -> tuple[str, ...]:
    pm = package_manager_for(caps)
    if pm is None:
        return ()
    return tuple(key for key, by_pm in _DESKTOPS.items() if pm in by_pm)


def unsupported_reason(caps: dict) -> str | None:
    if caps.get("error"):
        return f"Could not inspect this container: {caps['error']}"
    if package_manager_for(caps) is None:
        return (
            "This container has no supported package manager, so a desktop cannot "
            "be installed. Use a Debian, Ubuntu, Alpine, Fedora, Arch, openSUSE or "
            "Void image."
        )
    return None


def install_script(caps: dict, desktop_env: str = "xfce") -> str:
    pm = package_manager_for(caps)
    if pm is None:
        raise ValueError(unsupported_reason(caps))
    if desktop_env not in _DESKTOPS or pm not in _DESKTOPS[desktop_env]:
        raise ValueError(f"{desktop_env} is not available for this container")
    packages = [
        *_BASE[pm],
        *_EXTRAS[pm],
        *_DESKTOPS[desktop_env][pm],
    ]
    seen: set[str] = set()
    packages = [package for package in packages if not (package in seen or seen.add(package))]
    reliability = _APT_RELIABILITY if pm == "apt-get" else ""
    return f"""set -e
{_UPDATE[pm]}
{reliability}{_INSTALL[pm].format(packages=shlex.join(packages))}
gdk-pixbuf-query-loaders --update-cache >/dev/null 2>&1 || true
fc-cache -f >/dev/null 2>&1 || true
echo "desktop ready ({desktop_env})"
"""


async def install(
    container: str,
    caps: dict,
    desktop_env: str = "xfce",
    on_chunk=None,
    on_start=None,
) -> dict:
    script = install_script(caps, desktop_env)
    return await asyncio.to_thread(
        session_service.command_capture,
        container,
        ["/bin/sh", "-lc", script],
        timeout=None,
        on_chunk=on_chunk,
        on_start=on_start,
    )

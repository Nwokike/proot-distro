"""Runtime repairs for existing desktop containers.

These run on every session start, before the guest command: they repair files
that package installs do not get right under proot (machine-id, XFCE panel
plugins, stale browser alternatives).
"""

from __future__ import annotations

import os
import secrets
import threading
import xml.etree.ElementTree as ET
from pathlib import Path

# Autostart entries that fail under proot (no polkitd/logind/upower) and would
# pop an error dialog on every desktop start. Hidden with a user-level XDG
# override; the distro's own files are left untouched.
AUTOSTART_HIDE = {
    "xfce": (
        "xfce-polkit",
        "pulseaudio",
        "tracker-miner-fs-3",
        "geoclue-demo-agent",
        "update-notifier",
        "xiccd",
        "print-applet",
        "blueman",
        "nm-applet",
        "org.gnome.Evolution-alarm-notify",
        "xfce4-power-manager",
        "xscreensaver",
        "light-locker",
    ),
    "lxqt": (
        "lxqt-policykit-agent",
        "lxqt-powermanagement",
        "pulseaudio",
        "tracker-miner-fs-3",
        "geoclue-demo-agent",
        "update-notifier",
        "xiccd",
        "print-applet",
        "blueman",
        "nm-applet",
        "org.gnome.Evolution-alarm-notify",
    ),
}

# XFCE's default panel layout references these plugins, but neither works
# under proot (PulseAudio is provided by the app, and power management has no
# upower/logind). A missing plugin makes the panel ask to quit/remove, which
# kills the taskbar.
_DROP_PANEL_PLUGINS = {"pulseaudio", "power-manager-plugin"}


def remove_legacy_mozilla_repo(rootfs: Path) -> None:
    """Remove the Mozilla apt repo older builds wrote into Ubuntu containers.

    Those containers keep contacting packages.mozilla.org on every apt update
    even though 2.0.0 installs Epiphany. Remove only files that are clearly
    ours (the sources file names the Mozilla apt host)."""
    sources = rootfs / "etc/apt/sources.list.d/mozilla.sources"
    try:
        text = sources.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    if "packages.mozilla.org" not in text:
        return
    for relative in (
        "etc/apt/sources.list.d/mozilla.sources",
        "etc/apt/keyrings/packages.mozilla.org.asc",
        "etc/apt/preferences.d/mozilla",
    ):
        try:
            (rootfs / relative).unlink(missing_ok=True)
        except OSError:
            pass


def _browser_binary(rootfs: Path) -> str | None:
    """Guest path of a browser that is not Ubuntu's snap wrapper."""
    candidates = (
        ("usr/lib/firefox/firefox", "/usr/lib/firefox/firefox"),
        ("usr/bin/firefox-esr", "/usr/bin/firefox-esr"),
        ("usr/bin/firefox", "/usr/bin/firefox"),
        ("usr/bin/epiphany", "/usr/bin/epiphany"),
        ("usr/bin/falkon", "/usr/bin/falkon"),
    )
    for relative, guest in candidates:
        path = rootfs / relative
        if not path.is_file():
            continue
        target = path
        if path.is_symlink():
            try:
                target = path.resolve()
            except OSError:
                continue
        if target.is_file():
            try:
                head = target.read_text(encoding="utf-8", errors="ignore")[:4096].lower()
            except OSError:
                head = ""
            if "snap" in head:
                continue
        return guest
    return None


def _repair_browser_alternative(rootfs: Path) -> None:
    """Point x-www-browser/www-browser away from a stale snap wrapper."""
    browser = _browser_binary(rootfs)
    if browser is None:
        return
    for name in ("x-www-browser", "www-browser"):
        alternative = rootfs / "etc/alternatives" / name
        if not alternative.is_symlink():
            continue
        try:
            target = str(Path(os.readlink(alternative)))
        except OSError:
            continue
        target_path = (
            rootfs / target.lstrip("/") if target.startswith("/") else alternative.parent / target
        )
        try:
            wrapped = (
                target_path.is_file()
                and "snap"
                in target_path.read_text(encoding="utf-8", errors="ignore")[:4096].lower()
            )
        except OSError:
            wrapped = False
        if not wrapped:
            continue
        try:
            alternative.unlink()
            alternative.symlink_to(browser)
        except OSError:
            pass


_PANEL_LOCK = threading.Lock()


def _strip_xfce_panel_plugins(rootfs: Path) -> None:
    """Serialize concurrent session argv builds before touching panel XML."""
    with _PANEL_LOCK:
        _strip_xfce_panel_plugins_locked(rootfs)


def _strip_xfce_panel_plugins_locked(rootfs: Path) -> None:
    """Drop panel entries for plugins that cannot load under proot."""
    candidates = [
        rootfs / "etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml",
        rootfs / "root/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml",
        *rootfs.glob("home/*/.config/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml"),
    ]
    for path in candidates:
        if not path.is_file():
            continue
        try:
            tree = ET.parse(path)  # noqa: S314 - container-generated panel config
        except (ET.ParseError, OSError):
            continue
        root = tree.getroot()
        removed: set[str] = set()
        for plugins in root.iter("property"):
            if plugins.get("name") != "plugins":
                continue
            for child in list(plugins):
                if child.tag == "property" and child.get("value") in _DROP_PANEL_PLUGINS:
                    if child.get("name"):
                        removed.add(str(child.get("name")))
                    plugins.remove(child)
        if not removed:
            continue
        ids = {name.removeprefix("plugin-") for name in removed}
        for prop in root.iter("property"):
            if prop.get("name") != "plugin-ids":
                continue
            for value in list(prop):
                if value.tag == "value" and value.get("value") in ids:
                    prop.remove(value)
        try:
            tmp = path.with_name(path.name + ".tmp")
            tree.write(tmp, encoding="UTF-8", xml_declaration=True)
            os.replace(tmp, path)
        except OSError:
            pass


def _ensure_machine_id(rootfs: Path) -> None:
    """D-Bus refuses empty machine-id files; container images often ship them empty."""
    etc = rootfs / "etc/machine-id"
    var = rootfs / "var/lib/dbus/machine-id"
    value = ""
    try:
        if etc.is_file():
            value = etc.read_text(encoding="utf-8", errors="ignore").strip()
    except OSError:
        value = ""
    if len(value) != 32 or any(char not in "0123456789abcdefABCDEF" for char in value):
        value = secrets.token_hex(16)
        try:
            etc.parent.mkdir(parents=True, exist_ok=True)
            etc.write_text(value + "\n", encoding="utf-8")
        except OSError:
            return
    try:
        if not var.is_file() or var.stat().st_size == 0:
            var.parent.mkdir(parents=True, exist_ok=True)
            var.write_text(value + "\n", encoding="utf-8")
    except OSError:
        pass


_SHELL_FALLBACKS = (
    "/bin/sh",
    "/bin/ash",
    "/bin/bash",
    "/usr/bin/sh",
    "/usr/bin/ash",
    "/usr/bin/bash",
)


def ensure_login_shell(rootfs: Path) -> bool:
    """Repair passwd shells the image does not contain.

    Void names /bin/bash for root but ships dash/sh; proot-distro login checks
    the passwd shell before starting, so the container becomes unusable. Use
    the first shell that exists and is executable, idempotently."""
    rootfs = Path(rootfs)
    passwd = rootfs / "etc/passwd"
    try:
        lines = passwd.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return False
    fallback = next(
        (
            shell
            for shell in _SHELL_FALLBACKS
            if (rootfs / shell.lstrip("/")).is_file()
            and os.access(rootfs / shell.lstrip("/"), os.X_OK)
        ),
        None,
    )
    if fallback is None:
        return False
    changed = False
    repaired: list[str] = []
    for line in lines:
        fields = line.split(":")
        if len(fields) >= 7:
            shell = fields[6].strip()
            if shell and not (rootfs / shell.lstrip("/")).is_file():
                fields[6] = fallback
                line = ":".join(fields)
                changed = True
        repaired.append(line)
    if not changed:
        return False
    try:
        mode = passwd.stat().st_mode & 0o777
        temp = passwd.with_name(passwd.name + ".proot-tmp")
        temp.write_text("\n".join(repaired) + "\n", encoding="utf-8")
        os.chmod(temp, mode)
        os.replace(temp, passwd)
    except OSError:
        return False
    return True


def prepare_runtime(rootfs: Path) -> None:
    """Apply desktop fixes to an existing rootfs on every session start."""
    rootfs = Path(rootfs)
    ensure_login_shell(rootfs)
    remove_legacy_mozilla_repo(rootfs)
    _repair_browser_alternative(rootfs)
    _ensure_machine_id(rootfs)
    xfce = (rootfs / "usr/bin/startxfce4").is_file()
    lxqt = (rootfs / "usr/bin/startlxqt").is_file()
    if not (xfce or lxqt):
        return
    if xfce:
        _strip_xfce_panel_plugins(rootfs)
    autostart = rootfs / "etc/xdg/autostart"
    names = {name for group in AUTOSTART_HIDE.values() for name in group}
    for name in names:
        source = autostart / f"{name}.desktop"
        if not source.is_file():
            continue
        target = source.with_name(source.name + ".disabled-by-proot")
        if target.exists():
            # A package reinstall recreated the autostart file; drop it again.
            try:
                source.unlink()
            except OSError:
                pass
            continue
        try:
            source.rename(target)
        except OSError:
            pass
    if xfce:
        target = rootfs / "etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml"
        if not target.is_file():
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<channel name="xfwm4" version="1.0">\n'
                    '  <property name="general" type="empty">\n'
                    '    <property name="use_compositing" type="bool" value="false"/>\n'
                    "  </property>\n"
                    "</channel>\n",
                    encoding="utf-8",
                )
            except OSError:
                pass

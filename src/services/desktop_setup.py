"""Package-manager commands and the guest-side desktop setup script."""

from __future__ import annotations

import shlex

from services.desktop_catalog import DesktopRecipe

PM_UPDATE = {
    "apt-get": "apt-get update",
    "apk": "apk update",
    "dnf": "dnf -y makecache",
    "pacman": "pacman -Syu --noconfirm",
    "zypper": (
        "zypper --non-interactive --gpg-auto-import-keys clean -a && "
        "zypper --non-interactive --gpg-auto-import-keys refresh"
    ),
    "xbps": "xbps-install -Syu xbps && xbps-install -Sy",
}

PM_INSTALL = {
    "apt-get": "DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends {packages}",
    "apk": "apk add --no-cache {packages}",
    "dnf": "dnf install -y {packages}",
    "pacman": "pacman -S --noconfirm --needed {packages}",
    "zypper": (
        "zypper --non-interactive --gpg-auto-import-keys "
        "--auto-agree-with-licenses install {packages}"
    ),
    "xbps": "xbps-install -Sy {packages}",
}

PM_BASE = {
    "apt-get": ("dbus-x11",),
    "apk": ("dbus", "dbus-x11"),
    "dnf": ("dbus-daemon", "dbus-tools"),
    "pacman": ("dbus",),
    "zypper": ("dbus-1", "dbus-1-x11"),
    "xbps": ("dbus",),
}

PM_EXTRAS = {
    "apt-get": (
        "adwaita-icon-theme",
        "shared-mime-info",
        "desktop-file-utils",
        "fontconfig",
        "fonts-dejavu-core",
        "librsvg2-common",
        "openbox",
    ),
    "apk": (
        "adwaita-icon-theme",
        "gdk-pixbuf",
        "shared-mime-info",
        "desktop-file-utils",
        "font-dejavu",
        "fontconfig",
        "librsvg",
        "openbox",
    ),
    "dnf": (
        "adwaita-icon-theme",
        "shared-mime-info",
        "desktop-file-utils",
        "dejavu-sans-fonts",
        "librsvg2",
        "openbox",
    ),
    "pacman": (
        "adwaita-icon-theme",
        "shared-mime-info",
        "desktop-file-utils",
        "ttf-dejavu",
        "librsvg",
        "openbox",
    ),
    "zypper": (
        "adwaita-icon-theme",
        "shared-mime-info",
        "desktop-file-utils",
        "dejavu-fonts",
        "librsvg-2-2",
        "openbox",
    ),
    "xbps": (
        "adwaita-icon-theme",
        "shared-mime-info",
        "desktop-file-utils",
        "dejavu-fonts-ttf",
        "librsvg",
        "openbox",
    ),
}

PM_SIMULATE = {
    "apt-get": "apt-get -s -o Debug::NoLocking=1 install {packages}",
    "apk": "apk add --simulate --no-cache {packages}",
    "dnf": "dnf -y --assumeno install {packages}",
    "pacman": "pacman -Sp --print-format '%n %s' {packages}",
    "zypper": "zypper --non-interactive --dry-run install {packages}",
    "xbps": "xbps-install -Sny {packages}",
}

_APT_RELIABILITY = """
printf '%s\\n' 'APT::Sandbox::User "root";' 'Acquire::Retries "3";' \\
  'DPkg::Lock::Timeout "60";' > /etc/apt/apt.conf.d/99-proot-x11.conf
DEBIAN_FRONTEND=noninteractive dpkg --configure -a >/dev/null 2>&1 || true
"""

# Autostart entries that fail under proot (no polkitd/logind/upower) and would
# pop an error dialog on every desktop start. Hidden with a user-level XDG
# override; the distro's own files are left untouched.
_AUTOSTART_HIDE = {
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

# Firefox for Android keeps one content process; desktop Firefox preallocates
# several and Android's phantom-process killer then stops the whole app. These
# are defaults only: a user can change them in about:config.
_FIREFOX_PHONE_PREFS = """// proot-distro: fewer Firefox processes for Android.
pref("fission.webContentIsolationStrategy", 2);
pref("dom.ipc.processCount", 1);
pref("dom.ipc.processCount.webIsolated", 1);
pref("dom.ipc.forkserver.enable", false);
pref("browser.startup.homepage", "about:blank");
pref("browser.startup.page", 0);
pref("browser.newtabpage.enabled", false);
pref("dom.ipc.processPrelaunch.enabled", false);
pref("browser.preferences.defaultPerformanceSettings.enabled", false);
pref("network.process.enabled", false);
pref("layers.gpu-process.enabled", false);
pref("media.rdd-process.enabled", true);
pref("media.utility-process.enabled", true);
"""


def _setup_script(recipe: DesktopRecipe) -> str:
    """Desktop-specific setup that packages alone do not get right under proot."""
    blocks: list[str] = []
    hidden = _AUTOSTART_HIDE.get(recipe.id, ())
    if hidden:
        names = " ".join(shlex.quote(name) for name in hidden)
        blocks.append(
            f"""# Hide autostart entries that cannot work under proot.
mkdir -p "${{HOME:-/root}}/.config/autostart"
for name in {names}; do
  printf '[Desktop Entry]\\nType=Application\\nName=%s\\nHidden=true\\n' "$name" \\
    > "${{HOME:-/root}}/.config/autostart/$name.desktop"
done
"""
        )
    blocks.append(
        f"""# Keep Firefox's process count under Android's 32-process ceiling.
for d in /usr/lib*/firefox*; do
  [ -d "$d" ] || continue
  mkdir -p "$d/browser/defaults/preferences"
  cat > "$d/browser/defaults/preferences/99-proot-phone.js" <<'FFPREFS'
{_FIREFOX_PHONE_PREFS}FFPREFS
done
"""
    )
    return "\n".join(blocks)


def _packages(recipe: DesktopRecipe, pm: str, os_id: str) -> list[str]:
    browser = recipe.browser.get(pm)
    if pm == "apt-get" and os_id == "ubuntu" and browser == "firefox-esr":
        # Ubuntu's firefox package is a snap (unusable under proot). The
        # installer writes Mozilla's apt repo into the rootfs first.
        browser = "firefox"
    packages = [
        *PM_BASE.get(pm, ()),
        *PM_EXTRAS.get(pm, ()),
        *recipe.packages.get(pm, ()),
        *((browser,) if browser else ()),
    ]
    seen: set[str] = set()
    return [package for package in packages if not (package in seen or seen.add(package))]


def script_for(
    recipe: DesktopRecipe,
    pm: str,
    *,
    os_id: str = "",
    edited_script: str | None = None,
) -> str:
    if edited_script is not None:
        return edited_script
    packages = _packages(recipe, pm, os_id)
    reliability = _APT_RELIABILITY if pm == "apt-get" else ""
    starter = shlex.quote(recipe.start_command.split()[0])
    return f"""set -e
{PM_UPDATE[pm]}
{reliability}{PM_INSTALL[pm].format(packages=shlex.join(packages))}
{_setup_script(recipe)}gdk-pixbuf-query-loaders --update-cache >/dev/null 2>&1 || true
fc-cache -f >/dev/null 2>&1 || true
update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
command -v {starter} >/dev/null 2>&1 || {{ echo "desktop starter {starter} is missing" >&2; exit 1; }}
echo "desktop ready ({recipe.label})"
"""


def simulate_command(recipe: DesktopRecipe, pm: str, *, os_id: str = "") -> str:
    packages = _packages(recipe, pm, os_id)
    return PM_SIMULATE[pm].format(packages=shlex.join(packages))

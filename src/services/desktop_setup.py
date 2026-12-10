"""Package-manager commands and the guest-side desktop setup script."""

from __future__ import annotations

import shlex

from services.desktop_catalog import DesktopRecipe
from services.desktop_repairs import AUTOSTART_HIDE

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
    "zypper": "zypper --non-interactive --gpg-auto-import-keys install {packages}",
    "xbps": "xbps-install -Sy {packages}",
}

# Ubuntu's firefox is a 1:1snap1 transitional package; allow the pinned
# Mozilla deb (no epoch) to replace it instead of installing the snap wrapper.
PM_INSTALL_UBUNTU = (
    "DEBIAN_FRONTEND=noninteractive apt-get install -y --allow-downgrades "
    "--no-install-recommends {packages}"
)

PM_BASE = {
    "apt-get": ("dbus-x11",),
    "apk": ("dbus", "dbus-x11"),
    "dnf": ("dbus-daemon", "dbus-tools", "dbus-x11"),
    "pacman": ("dbus",),
    "zypper": ("dbus-1", "dbus-1-daemon"),
    "xbps": ("dbus",),
}

PM_EXTRAS = {
    "apt-get": (
        "adwaita-icon-theme",
        "hicolor-icon-theme",
        "gtk-update-icon-cache",
        "shared-mime-info",
        "desktop-file-utils",
        "fontconfig",
        "fonts-dejavu-core",
        "librsvg2-common",
        "openbox",
        "x11-xserver-utils",
    ),
    "apk": (
        "adwaita-icon-theme",
        "hicolor-icon-theme",
        "gdk-pixbuf",
        "gtk-update-icon-cache",
        "shared-mime-info",
        "desktop-file-utils",
        "font-dejavu",
        "fontconfig",
        "librsvg",
        "openbox",
        "xrdb",
    ),
    "dnf": (
        "adwaita-icon-theme",
        "hicolor-icon-theme",
        "gtk-update-icon-cache",
        "shared-mime-info",
        "desktop-file-utils",
        "dejavu-sans-fonts",
        "librsvg2",
        "openbox",
        "xrdb",
    ),
    "pacman": (
        "adwaita-icon-theme",
        "hicolor-icon-theme",
        "gtk-update-icon-cache",
        "shared-mime-info",
        "desktop-file-utils",
        "ttf-dejavu",
        "librsvg",
        "openbox",
        "xorg-xrdb",
    ),
    "zypper": (
        "adwaita-icon-theme",
        "hicolor-icon-theme",
        "gtk3-tools",
        "shared-mime-info",
        "desktop-file-utils",
        "dejavu-fonts",
        "librsvg-2-2",
        "openbox",
        "xrdb",
    ),
    "xbps": (
        "adwaita-icon-theme",
        "hicolor-icon-theme",
        "gtk-update-icon-cache",
        "shared-mime-info",
        "desktop-file-utils",
        "dejavu-fonts-ttf",
        "librsvg",
        "openbox",
        "xrdb",
    ),
}

PM_SIMULATE = {
    # Match the real install: apt's default dry-run includes Recommends.
    "apt-get": (
        "apt-get update >/dev/null 2>&1 && "
        "apt-get -s --no-install-recommends -o Debug::NoLocking=1 install {packages}"
    ),
    # pacman -Sp takes db.lck and apk --simulate has no reliable delta; neither
    # is probed, so the chooser keeps its estimate instead.
    "dnf": "dnf --assumeno install {packages}",
    "zypper": "zypper --non-interactive install --dry-run {packages}",
    "xbps": "xbps-install -Sny {packages}",
}

_APT_RELIABILITY = """
printf '%s\\n' 'APT::Sandbox::User "root";' 'Acquire::Retries "3";' \\
  'DPkg::Lock::Timeout "60";' > /etc/apt/apt.conf.d/99-proot-x11.conf
DEBIAN_FRONTEND=noninteractive dpkg --configure -a >/dev/null 2>&1 || true
"""

# Autostart entries that fail under proot are hidden by desktop_repairs.

# XFCE's default panel layout references plugins that cannot load under proot;
# desktop_repairs strips those panel entries and the install removes the packages.
_PANEL_DROP_PACKAGES = {
    "apt-get": (
        "DEBIAN_FRONTEND=noninteractive apt-get remove -y "
        "xfce4-pulseaudio-plugin xfce4-power-manager >/dev/null 2>&1 || true"
    ),
    "dnf": "dnf remove -y xfce4-pulseaudio-plugin xfce4-power-manager >/dev/null 2>&1 || true",
    "pacman": (
        "pacman -R --noconfirm xfce4-pulseaudio-plugin xfce4-power-manager >/dev/null 2>&1 || true"
    ),
    "zypper": (
        "zypper --non-interactive remove xfce4-pulseaudio-plugin xfce4-power-manager "
        ">/dev/null 2>&1 || true"
    ),
    "xbps": ("xbps-remove -y xfce4-pulseaudio-plugin xfce4-power-manager >/dev/null 2>&1 || true"),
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
    hidden = AUTOSTART_HIDE.get(recipe.id, ())
    if hidden:
        names = " ".join(shlex.quote(name) for name in hidden)
        blocks.append(
            f"""# Hide autostart entries that cannot work under proot.
mkdir -p "${{HOME:-/root}}/.config/autostart"
for name in {names}; do
  printf '[Desktop Entry]\\nType=Application\\nName=%s\\nHidden=true\\n' "$name" \\
    > "${{HOME:-/root}}/.config/autostart/$name.desktop"
  # XFCE/LXQt still start some of these from the system autostart directory.
  f="/etc/xdg/autostart/$name.desktop"
  [ -f "$f" ] && mv "$f" "$f.disabled-by-proot" 2>/dev/null || true
done
"""
        )
    # A missing icon cache makes libwnck abort the XFCE panel with
    # "default_icon_at_size: assertion failed (base)".
    blocks.append(
        """# Build the icon/mime caches that --no-install-recommends skips.
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  for theme in /usr/share/icons/*; do
    [ -f "$theme/index.theme" ] || continue
    gtk-update-icon-cache -f -t "$theme" >/dev/null 2>&1 || true
  done
fi
if command -v update-mime-database >/dev/null 2>&1; then
  update-mime-database /usr/share/mime >/dev/null 2>&1 || true
fi
"""
    )
    if recipe.id == "xfce":
        blocks.append(
            """# Xlorie has no compositor/GPU; XFCE's compositor conflicts with it
# and leaves the panel/window decorations unstable.
mkdir -p /etc/xdg/xfce4/xfconf/xfce-perchannel-xml
cat > /etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfwm4.xml <<'XFWM'
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfwm4" version="1.0">
  <property name="general" type="empty">
    <property name="use_compositing" type="bool" value="false"/>
  </property>
</channel>
XFWM
rm -rf "${HOME:-/root}/.cache/sessions"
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
    if pm == "zypper" and os_id != "opensuse-tumbleweed":
        # Leap ships dbus-launch in dbus-1-x11; Tumbleweed does not have it.
        packages.append("dbus-1-x11")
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
    install = PM_INSTALL_UBUNTU if pm == "apt-get" and os_id == "ubuntu" else PM_INSTALL[pm]
    panel_drop = _PANEL_DROP_PACKAGES.get(pm, "") if recipe.id == "xfce" else ""
    ubuntu_firefox = ""
    ubuntu_browser_install = ""
    ubuntu_browser = ""
    install_packages = packages
    if pm == "apt-get" and os_id == "ubuntu" and "firefox" in packages:
        install_packages = [package for package in packages if package != "firefox"]
        ubuntu_firefox = """if dpkg-query -W -f='${Version}' firefox 2>/dev/null | grep -q '^1:1snap1'; then
  apt-get purge -y firefox >/dev/null 2>&1 || dpkg --purge --force-depends firefox >/dev/null 2>&1 || true
  apt-get -f install -y >/dev/null 2>&1 || true
fi
apt-cache policy firefox 2>/dev/null | sed -n '1,4p' || true
"""
        ubuntu_browser_install = (
            "DEBIAN_FRONTEND=noninteractive apt-get install -y --allow-downgrades "
            "--no-install-recommends firefox || true\n"
        )
        ubuntu_browser = """browser=""
for candidate in /usr/lib/firefox/firefox /usr/bin/firefox-esr /usr/bin/firefox; do
  if [ -x "$candidate" ] && "$candidate" --version 2>&1 | grep -qi "Mozilla Firefox"; then
    browser="$candidate"
    break
  fi
done
if [ -z "$browser" ]; then
  echo "Firefox could not start; installing Epiphany"
  DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends epiphany-browser || true
  if [ -x /usr/bin/epiphany ]; then
    browser=/usr/bin/epiphany
  fi
fi
if [ -n "$browser" ]; then
  update-alternatives --install /usr/bin/x-www-browser x-www-browser "$browser" 40 >/dev/null 2>&1 || true
  update-alternatives --set x-www-browser "$browser" >/dev/null 2>&1 || true
  update-alternatives --install /usr/bin/www-browser www-browser "$browser" 40 >/dev/null 2>&1 || true
  update-alternatives --set www-browser "$browser" >/dev/null 2>&1 || true
  echo "browser: $browser"
else
  echo "no working browser found (Firefox and Epiphany both failed)" >&2
fi
"""
    return f"""set -e
{PM_UPDATE[pm]}
{reliability}{ubuntu_firefox}{install.format(packages=shlex.join(install_packages))}
{ubuntu_browser_install}{ubuntu_browser}{panel_drop}
{_setup_script(recipe)}gdk-pixbuf-query-loaders --update-cache >/dev/null 2>&1 || true
fc-cache -f >/dev/null 2>&1 || true
update-desktop-database /usr/share/applications >/dev/null 2>&1 || true
command -v {starter} >/dev/null 2>&1 || {{ echo "desktop starter {starter} is missing" >&2; exit 1; }}
echo "desktop ready ({recipe.label})"
"""


def simulate_command(recipe: DesktopRecipe, pm: str, *, os_id: str = "") -> str:
    packages = _packages(recipe, pm, os_id)
    return PM_SIMULATE[pm].format(packages=shlex.join(packages))

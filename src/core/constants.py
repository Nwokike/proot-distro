"""Identity and distribution constants.

APP_VERSION/APP_BUILD_NUMBER are the in-app source of truth; pyproject.toml
does not ship inside the APK.
"""

from __future__ import annotations

APP_NAME = "Proot Distro X11"
APP_VERSION = "2.1.1"
APP_BUILD_NUMBER = 10

REPO_OWNER = "Nwokike"
REPO_NAME = "proot-distro"
GITHUB_RELEASES_URL = f"https://github.com/{REPO_OWNER}/{REPO_NAME}/releases/latest"
UPDATE_CONFIG_URL = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/main/version.json"
PLAY_STORE_URL = "https://play.google.com/store/apps/details?id=ng.kiri.prootdistro"
GITHUB_REPO_URL = f"https://github.com/{REPO_OWNER}/{REPO_NAME}"
GITHUB_ISSUES_URL = f"{GITHUB_REPO_URL}/issues"
PRIVACY_POLICY_URL = "https://kiri.ng/privacy"
TERMS_OF_SERVICE_URL = "https://kiri.ng/terms"
# Play users rate on the store; desktop users rate on GitHub.
CONTACT_EMAIL = "onyeka@kiri.ng"
KIRI_APPS_PLAY_URL = "https://play.google.com/store/apps/dev?id=5797833969564243342"
KIRI_APPS_URL = "https://kiri.ng/projects"

STORAGE_ONBOARDING_DONE = "proot_onboarding_done"

PREF_THEME_MODE = "theme_mode"
PREF_DOCKER_TOKEN = "docker_token"  # noqa: S105
PREF_DISPLAY_SETTINGS = "display_settings"
PREF_TERMINAL_SETTINGS = "terminal_settings"
PREF_ENV_DEFAULTS = "env_defaults"
PREF_ENV_REMOVED = "env_removed"
PREF_DEFAULT_USERNAME = "default_username"
PREF_CONTAINER_USERS = "container_users"
PREF_APP_PRESETS = "app_presets"
PREF_DESKTOP_RECIPES = "desktop_recipes"
PREF_DESKTOP_SELECTION = "desktop_selection"

NOTIFICATION_ICON = "ic_stat_prootdistro"
NOTIFICATION_ID_FGS = 1
NOTIFICATION_ID_GUEST_BASE = 3000
NOTIFICATION_ACTION_EXIT = "exit"
NOTIFICATION_ACTION_MIC = "mic"
NOTIFICATION_ACTION_OPEN = "open"
NOTIFICATION_ACTION_WAKELOCK = "wakelock"
NOTIFICATION_CHANNEL_SESSIONS = "sessions"
NOTIFICATION_CHANNEL_SESSIONS_NAME = "Sessions"
NOTIFICATION_CHANNEL_GUEST = "guest-apps"
NOTIFICATION_CHANNEL_GUEST_NAME = "Guest apps"

AD_SLOT_NO_CONTAINERS = "no-containers"
AD_SLOT_SEARCH_EMPTY = "search-empty"
AD_SLOT_CONTAINERS = "containers-1"
AD_SLOT_INSTALL_LIST = "install-list-1"
AD_SLOT_FILES = "files-1"
AD_SLOT_FILES_EMPTY = "files-empty"
AD_SLOT_TERMINAL = "terminal-1"
AD_SLOT_DISPLAY = "display-1"
AD_SLOT_BUILD = "build-1"
AD_SLOT_SETTINGS_1 = "settings-1"
AD_SLOT_SETTINGS_2 = "settings-2"
AD_SLOT_SETTINGS_3 = "settings-3"
AD_SLOT_SETTINGS_APPEARANCE = "settings-appearance"
AD_EVERY_ROWS = 5

GUEST_HOME = "/root"
GUEST_X11_DIR = "/tmp/x11"  # noqa: S108

COMPRESS_EXT = {
    "gzip": ".tar.gz",
    "bzip2": ".tar.bz2",
    "xz": ".tar.xz",
    "zstd": ".tar.zst",
    "none": ".tar",
}
ARCHIVE_SUFFIXES = (".tar.gz", ".tar.bz2", ".tar.xz", ".tar.zst", ".tar")

APP_PRESETS = (
    ("Terminal", "xterm"),
    ("Files", "thunar"),
    ("Browser", "firefox"),
    ("Text editor", "mousepad"),
    ("Image editor", "gimp"),
    ("Office", "libreoffice"),
    ("VS Code", "code"),
)
SEARCH_LIMIT_DEFAULT = 25
LOW_BATTERY_PCT = 20

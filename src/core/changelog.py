"""Bundled changelog — the offline "What's New" for the current build."""

from __future__ import annotations

CHANGELOG: dict[str, str] = {
    "1.2.1": (
        "• Desktop installation removed: run any command on its own display; a desktop is just a command such as startxfce4\n"
        "• Microphone is off at display start; the toolbar button is the only switch and asks Android for the grant when turned on\n"
        "• Presets refresh on their own and have a refresh button, in the display sheet and on the Display tab\n"
        "• A container's sheet shows only its own presets; detected apps get a no-sandbox checkbox\n"
        "• Share works without a tunnel: the local and Wi-Fi URLs open a sign-in page where the access code is typed\n"
        "• The keyboard opens through the noVNC panel; fullscreen hides the status and navigation bars\n"
        "• Guest app notifications are forwarded as Android notifications (best effort)\n"
        "• Arch pacman works under proot (sandbox disabled, download user fixed)\n"
        "• Ads placed between Distros and Presets, every five presets, and after the Home install list\n"
        "• Terminal default theme follows the app mode: Dracula in dark, Colab Light in light\n"
        "• Play device support restored: microphone, touchscreen and leanback are no longer required features\n"
        "• Files list sits closer to the top; banners stay between sections"
    ),
    "1.3.0": "",
    "2.0.0": (
        "• The Android runtime bridge (pyjnius) and Xorg's keyboard compiler (xkbcomp) ship inside the app, so the native display starts on a clean install\n"
        "• The X server process keeps Android's own linker path; only xkbcomp gets the bundled X11 libraries (fixes the system sqlite/OpenSSL link error)\n"
        "• Pause/resume no longer throws the wakelock lifecycle error\n"
        "• Native X11 display: Termux:X11's Xlorie runs inside the app and renders straight to an Android Surface — a real X server, no browser viewer, no RFB\n"
        "• The desktop opens as a real Android window with its own toolbar, gestures, soft keyboard/IME, clipboard sync and PiP\n"
        "• Tapping the session notification (or its Open display action) returns to the running desktop, even after the app was closed\n"
        "• Fresh installs open the display fullscreen; it follows the current Android window in portrait, landscape, split-screen and freeform, and Native/Automatic choices persist after closing Settings\n"
        "• Every Termux:X11 preference is inline on the Settings page and in the open-display sheet — resolution, scale, orientation, fullscreen, touch mode, pointer capture, keyboard, extra keys, user actions and clipboard — and changes apply to a running display immediately\n"
        "• The native Preferences screen keeps its header and list inside the status/navigation bars (safe area)\n"
        "• Detected .desktop apps show their real icons; apps without one keep the generic icon\n"
        "• Home is desktop-first: tapping a container opens its desktop; with no desktop the main action is Install desktop, and Manual display stays beside it\n"
        "• Install desktop offers XFCE and LXQt. XFCE is recommended for every phone; LXQt stays as the lighter option. Both have the live package log and Stop, and any other desktop can be added by its start command after installing it in the terminal\n"
        "• Pin any preset or detected app to the Android home screen with its real icon; a preset without an icon uses the app icon, and a failed pin reports the real reason. The signed payload travels in the shortcut's data URI, so ShortcutInfo no longer rejects a Bundle extra. Tapping it starts that app on a display with the app-wide proot compatibility environment, and a removed container is reported instead of crashing\n"
        "• Pinned shortcuts are signed with a per-install key, so another app cannot forge a deep link that runs a command in your container\n"
        "• Multiple displays run side by side, each in its own tagged native window\n"
        "• The light theme uses the app icon's exact navy (#001761) for primary actions, and the Home and Display buttons now say Manual display\n"
        "• Picture-in-picture is on by default: Home or Recents keeps the display floating instead of hiding it\n"
        "• Closing a native display window now only detaches it: the desktop, its apps and audio keep running, and Open from the notification or Running row brings the same window back; Stop/Exit is the only teardown\n"
        "• Firefox, Electron, Chromium and QtWebEngine start under proot with the app-wide sandbox compatibility environment and software X11 rendering; a per-app no-sandbox switch remains as a backup\n"
        "• XFCE keeps its panel, taskbar and window buttons on Debian, Ubuntu, openSUSE and Alpine (icon cache, xrdb, no compositor conflict); LXQt menus show All Applications, and Debian 12 LXQt installs even without lxqt-menu-data\n"
        "• Alpine XFCE starts: the app disables glycin's image-loader sandbox with GLYCIN_DISABLE_SANDBOX, so libwnck's PNG icon path no longer aborts the panel\n"
        "• XFCE no longer installs or references the PulseAudio and Power Manager panel plugins, so the panel stops asking to quit or remove them and the taskbar stays\n"
        "• Desktop installs work on Tumbleweed, Leap, Fedora, Arch and Manjaro (correct zypper option order, real Fedora packages, pacman 6/7-aware sandbox handling); the exact-size check now matches the real install flags and never collides with the install itself (one package-manager operation per container, and Install cancels a running size check). Arch/Manjaro and Alpine skip the dry-run because pacman's print mode takes the database lock and apk has no reliable delta\n"
        "• Retrying a Manjaro install after a force-stop clears pacman's stale database lock, but only when no package manager is still alive, so the install continues instead of failing forever\n"
        "• Manjaro, Ubuntu and openSUSE Leap are on Home; Ubuntu is the last tile, and Manjaro's pacman 6 no longer prints an unknown DisableSandbox warning\n"
        "• openSUSE Leap desktops start: dbus-1-daemon is installed, and every container gets a valid D-Bus machine-id instead of the empty files that made dbus-launch fail\n"
        "• Alpine Chromium starts from the preset and the menu without a per-app flag (the Alpine launcher reads CHROMIUM_USER_FLAGS)\n"
        "• Ubuntu uses Epiphany as its browser (a real Ubuntu deb); the Firefox/Chromium snap transitions and the Mozilla repository workaround are gone. Other distributions keep Firefox. Ubuntu is back on Home as the last tile, and search still installs it\n"
        "• Detected app icons now resolve dotted theme names (org.xfce.* and similar), and stale icon caches are refreshed; home-screen shortcuts use a raster variant when the theme only has SVG, and apps without an icon use the app icon instead of failing\n"
        "• Detected apps that hand off and exit, such as Thunar or a terminal server, keep their display open instead of disappearing; the real launcher exit is written to Display logs. Terminal-only entries open in the container's terminal emulator, and quoted Exec arguments are preserved\n"
        "• A pinned shortcut is consumed once: closing its display no longer relaunches the same app when you return. Install jobs keep running when the app is minimized or reopened, and a closed page can no longer leave a job stuck as running\n"
        "• QtWebEngine apps such as Falkon get the sandbox opt-out they need, and Manual display has a per-app no-sandbox switch as a backup\n"
        "• The desktop chooser calculates the real download for this container; a second desktop reuses shared packages and is much smaller\n"
        "• Removing a container stops its sessions and clears its image cache when no other container uses it\n"
        "• Start X display in your shell now exports DISPLAY over the guest's own /tmp (no xauth file), with shared-tmp shells handled\n"
        "• A desktop or CLI display that ends cleanly closes its native window; Stop during startup leaves no ghost running row, and an app display stays open after its launcher exits until you press Stop\n"
        "• Resetting an insecure-registry container restores the original if the reinstall fails, instead of losing it\n"
        "• Every compatibility variable is a normal row in Default environment: edit or remove a built-in and it really changes shells and displays; Restore defaults brings the app's values back\n"
        "• Audio out and the microphone keep working through the in-app PulseAudio; the microphone is on when a display starts, the source is loaded before the guest app, and any surface can turn it off (the permission is requested again whenever it is needed)\n"
        "• Guest app notifications are still forwarded as Android notifications\n"
        "• The Xvnc, noVNC, WebView and LAN/tunnel sharing payloads are removed; QEMU now ships the shared-library closure itself (QEMU 11.1.4)\n"
        "• Updated proot-distro to 5.11.0"
    ),
    "2.0.1": (
        "• An app that exits closes its display again; a crash still shows the real reason, and the exit reason is kept in Display logs\n"
        "• The no-sandbox switch is a manual backup for every app, starts off, and the row shows the full command with the flag appended when checked\n"
        "• The Default environment dialog scrolls, with auto-scroll on\n"
        "• The app checks for updates on every start, resume and reconnect; the About row changes to Update available without a press"
    ),
    "2.1.0": (
        "• Linux user management: choose a username at onboarding; new containers create it with sudo. Each container card shows a user pill after its name, so terminal, display, desktop and file launches use the selected user and root stays one tap away. New Linux user adds more users to the same container, each with a home and an optional password; Reset recreates the recorded user, and root explains why its own password is not managed\n"
        "• Honest app list: XFCE's exo-open Web Browser/File Manager/Terminal stubs, missing TryExec entries and desktop-menu-only entries are no longer listed; real Firefox, Thunar and terminal entries stay\n"
        "• Void Linux (glibc and musl) is on Home, pulled from the official GHCR images; a missing passwd shell falls back to an installed shell so Void can start\n"
        "• Sudo works across distros: openSUSE asks for your user's password instead of root's, Fedora gets a per-user rule and its execute-only sudo is made readable for PRoot's loader (before this, only root could run it), and Void receives the shadow/PAM database its minimal image lacks. A password is reported set only after it is written and verified; failures show the real reason\n"
        "• The display uses the session user's HOME and runtime directory, and non-root users get the bundled fonts system-wide\n"
        "• The notification has a Keep awake action, and Settings shows Android's battery-optimization state with a direct exemption request\n"
        "• Long-press the app icon for Terminal <container> and Desktop <container> shortcuts, each with its own icon; pinned app shortcuts still open the display directly\n"
        "• Files upload streams from the picked file with real progress, so large uploads no longer hang or run out of memory"
    ),
    "2.1.1": (
        "• Display settings such as Scaled 150% apply to the next display without closing the app: the X11 window re-reads the settings file every time it starts\n"
        "• A pinned app shortcut, and the launcher's Desktop <container> action, open the app, bring up the display and then put the app's own screen away; the display keeps running, and the app icon or the notification brings the app back. The in-between page with Open app is gone. Opening a desktop by tapping inside the app keeps the app open\n"
        "• A saved desktop choice is no longer treated as an installed desktop: after Reset, or when the desktop was removed in the terminal, the card offers Install desktop instead of starting a command that is not there. Reset drops the saved choice, and restoring a backup refreshes what the cards know\n"
        "• Dark mode uses a lifted brand blue (#4067E7) for primary buttons and accents instead of the generic light blue\n"
        "• A display whose start command is missing says <command> is not installed in <container> instead of exiting with code 127"
    ),
    "1.2.0": (
        "• Display engine rebuilt: TigerVNC's X server (Xvnc) runs INSIDE the app\n"
        "• Audio out and microphone for guest apps (PulseAudio, per-display bus)\n"
        "• The viewer is upstream noVNC, verbatim: the keyboard really opens\n"
        "• Fit-to-screen letterboxing; the whole desktop stays visible\n"
        "• Any CPU architecture: QEMU user-mode bundled for foreign-arch images\n"
        "• Desktop-aware shells: Start X display exports DISPLAY into your shell\n"
        "• Every Xvnc/PulseAudio option exposed: depth, fps, quality, viewers,\n"
        "  privacy, timeouts, clipboard cap, audio rate/latency/mode, mic format\n"
        "• Saved presets: name any app command and start it in one tap\n"
        "• App detection reads the container's own application entries\n"
        "• Failures tell the truth (Failed rows, whole-tree Stop, orphan sweep)\n"
        "• Storage shows containers vs OCI cache, real image sizes and sweeps\n"
        "• Core X fonts ship inside the APK, so text needs no guest install\n"
        "• Settings hub, Help screen, bundled license texts and docs"
    ),
    "1.1.0": (
        "• X11 display: GUI apps and full desktops streamed inside the app\n"
        "• One tap from the Display tab: install desktop support, start, use\n"
        "• Single-app mode: any command alone on its own :N display\n"
        "• Multi-display sessions with globally unique display numbers\n"
        "• Full input (tap, drag, scroll, keyboard) plus clipboard sync\n"
        "• Share on your Wi-Fi (LAN) or through a public tunnel, access-code protected\n"
        "• Pillow built with XCB in CI, so screen capture actually works\n"
        "• Minimal desktop install: only what a session needs, DE extras apart\n"
        "• Display toolbar: shell for the container, live output panel, fullscreen\n"
        "• Fixed: black desktops (TCP listen, guest XAUTHORITY, glycin sandbox)\n"
        "• Flet family moved to 1.1.0"
    ),
    "1.0.1": (
        "• Background running: persistent notification keeps sessions alive\n"
        "• Exit App button in Settings\n"
        "• Live Activity Terminal in Settings for on-device diagnostics\n"
        "• Fixed container names for namespaced Docker images\n"
        "• Files modal crash fix, downloads and uploads working\n"
        "• Search results under the search bar, banner placement fixed\n"
        "• Terminal: real Clear, Select All, FAB in non-fullscreen"
    ),
    "1.0.0": (
        "• Real Linux containers on Android, no root, no Termux\n"
        "• Install any Docker image: type a reference or search Docker Hub\n"
        "• Interactive shells in every container, with the extra-keys bar\n"
        "• Manage containers: rename, back up, restore, copy, reset, remove\n"
        "• Light and dark themes, following the system by default"
    ),
}


def _version_key(version: str) -> tuple[tuple[int, ...], str]:
    """Stdlib-only dotted-int sort key ('1.10.0' > '1.9.0'); odd suffixes
    sort by their raw string so ordering stays deterministic."""
    head = version.split("-", 1)[0].split("+", 1)[0]
    parts = head.split(".")
    if all(p.isdigit() for p in parts):
        return (tuple(int(p) for p in parts), version)
    return ((), version)


def notes_for(version: str) -> str:
    """The changelog entry for a version, falling back to the newest one.

    Newest = highest version key (dict insertion order is not guaranteed to
    be newest-first once older versions are appended below the head).
    """
    if version in CHANGELOG:
        return CHANGELOG[version]
    if not CHANGELOG:
        return ""
    newest = max(CHANGELOG, key=_version_key)
    return CHANGELOG[newest]

# Device test matrix

Manual pass for the Android build. Each line is `action -> expected`. Note the
device and Android version at the end.

Device: ____________________  Android: ______  Build: 2.0.0 (build 7)

## 1. Icons and shortcuts

- [ ] Fresh Debian container, install XFCE. Thunar, Mousepad and XFCE Terminal rows use their real dotted icons (org.xfce...), not the generic icon.
- [ ] Install VS Code in the container. Its detected row shows the VS Code icon; an app with no Icon= keeps the generic icon.
- [ ] Pin Thunar (dotted/SVG icon) and VS Code (PNG icon). The new home-screen shortcuts show the real app icons; an SVG-only app falls back to the app icon, not a blank.
- [ ] Tap a pinned Zcode-style shortcut: the app opens once and starts that display.
- [ ] Close the native display window (X, detach) and return to the app: the display does not reopen.
- [ ] Stop the display, background the app, reopen from Recents: the display does not start again.
- [ ] Enable Android's "Don't keep activities", repeat the close/reopen: no replay.
- [ ] Tap the same shortcut again while the app is running: it opens once; a cold start by shortcut also opens once.
- [ ] Remove and re-add an old shortcut whose icon is stale: the new pin uses the current icon. Record the launcher; pinned icons are launcher-owned.

## 2. Install jobs

- [ ] Start an XFCE install. Minimize the app for 30 to 60 seconds, reopen: the job is still running or already successful, never "interrupted".
- [ ] Press Back to close the activity while installing (foreground service alive), reopen: same result, no interrupted row, progress/log continue.
- [ ] Let the install finish while the app is backgrounded: the job becomes Success; Open desktop is offered on reopen.
- [ ] Stop an install from the dialog or the notification: the job becomes Stopped, the daemon/packages stop, and no spinner remains.
- [ ] Force-stop the app mid-install (swipe task away): the next cold start marks it Interrupted and keeps the log. This is the only honest interrupted case.
- [ ] Start two installs in different containers: both run in parallel; a second install in the same container is refused with a readable message.

## 3. Ubuntu and browsers

- [ ] Ubuntu is not on Home; typing `ubuntu` in the install/search field still installs it.
- [ ] In a fresh Ubuntu container, Install desktop offers XFCE and LXQt. XFCE installs without packages.mozilla.org, and `/etc/apt/sources.list.d/mozilla.sources` stays absent.
- [ ] In an old Ubuntu container from a 1.3.0 build, the same install removes the legacy Mozilla sources/keyring/prefs before apt runs.
- [ ] Ubuntu's browser is Epiphany and is the default x-www-browser/www-browser; it launches from the desktop menu.
- [ ] Other distros still install Firefox (or firefox-esr) as the desktop browser.

## 4. Sandbox compatibility

- [ ] Chromium and an Electron app (VS Code) start from a detected row without a per-app flag.
- [ ] Falkon or qutebrowser starts without a sandbox error; the QtWebEngine environment is present (`QTWEBENGINE_DISABLE_SANDBOX=1`).
- [ ] The per-app no sandbox switch exists in the app row and in the Manual display sheet; toggling it changes the launch command.
- [ ] Firefox starts from a detected row and from the desktop menu.

## 5. Desktop and display lifecycle

- [ ] XFCE keeps its panel, taskbar and window buttons on Debian, Ubuntu, Alpine, Fedora, Arch/Manjaro and openSUSE; LXQt menus show All Applications.
- [ ] Press Stop during a display start: the row disappears and the app does not later claim a running display or inject a dead DISPLAY into a shell.
- [ ] Run a CLI file in a display (Display from the file preview): when it exits 0, the display row clears and the native window closes.
- [ ] Close the native window by X while the desktop runs: the session stays alive, the notification still says it is running, and Open reopens the same window.
- [ ] Turn the mic off and on from the notification and the Running row; a failed toggle reports a failure and never leaves the row saying mic-on while audio is dead.
- [ ] Kill Xvnc/Xlorie from a shell: the row becomes Failed with a reason and Retry/Dismiss.

## 6. Settings and UI

- [ ] Appearance & Theme, then one banner, then Display & Terminal on Settings.
- [ ] Display defaults render inline; every Termux:X11 option changes a live display immediately and persists after closing Settings.
- [ ] Default environment shows the built-in compatibility variables (ELECTRON_DISABLE_SANDBOX, MOZ_*, CHROMIUM_*, QTWEBENGINE_*, GLYCIN_*, LIBGL_ALWAYS_SOFTWARE, GDK_BACKEND, QT_QPA_PLATFORM) with the user's extra rows above them.
- [ ] Home has no Ubuntu tile; Manjaro, Leap, Tumbleweed, Fedora, Arch, Kali, Alpine and Debian are present.
- [ ] README screenshots all resolve; no more than 12 unique images.

## 7. Files, backups and reinstall safety

- [ ] Browse a container, preview text, image and binary; run a file in a display and in a terminal from its own folder.
- [ ] Back up a container to a folder and restore it.
- [ ] Remove a container: its shells/displays stop and its cached image is deleted only when no other container uses it.
- [ ] Reset an insecure-registry container with the network off: the original container is restored, not lost.
- [ ] Remove and reinstall a container with the same name: no stale icon/app row survives.

## 8. Background and updates

- [ ] Start a display and a shell, press Home for two minutes: the foreground notification persists and both survive.
- [ ] Notification tap/Open returns to the running display; Exit tears down shells and displays.
- [ ] About shows Version 2.0.0, build 7, Flet 1.1.4.
- [ ] When the feed is live, the update check offers 2.0.0; with no feed it says no update feed yet.

Device: ____________________  Android: ______  Result: PASS / FAIL

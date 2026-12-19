# Device test matrix

Manual pass for the Android build. Each line is `action -> expected`. Note the
device and Android version at the end.

Device: ____________________  Android: ______  Build: 2.1.1 (build 10)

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

- [ ] Ubuntu is the last Home tile; typing `ubuntu` in the install/search field still installs it.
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
- [ ] Open Thunar or another single-instance/daemonizing app from Apps: when its launcher exits, the display stays open and Display logs records the exit. Closing an app after normal use also leaves the display until Stop.
- [ ] Open a terminal-only entry (Terminal=true) from Apps: it opens inside the container's terminal emulator, not an empty display.
- [ ] Force-stop mid-Manjaro install, reopen, Retry: the stale pacman lock is cleared (no "unable to lock database") and the install completes. A live package manager started in a shell after reopening is not killed.

## 6. Settings and UI

- [ ] Appearance & Theme, then one banner, then Display & Terminal on Settings.
- [ ] Display defaults render inline; every Termux:X11 option changes a live display immediately and persists after closing Settings.
- [ ] Default environment shows the built-in compatibility variables as the same editable rows as user variables. Edit one, remove another, Save, open a new shell and a display: both changes apply. Restore defaults brings the removed/edited built-ins back; user-added rows survive.
- [ ] Home ends with Ubuntu; Manjaro, Leap, Tumbleweed, Fedora, Arch, Kali, Alpine and Debian come before it.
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
- [ ] About shows Version 2.1.1, build 10, Flet 1.1.4.
- [ ] When the 2.1.1 feed is live, the update check offers 2.1.1; with no feed it says no update feed yet.

## 9. Upgrade from 1.2.1

- [ ] Install the v1.2.1 APK, create a container and install XFCE, then open its desktop once.
- [ ] Install 2.1.1 over it (same signing key): the container and its installed desktop are still there, and the desktop starts in the native X11 window with no old Xvnc/noVNC window.
- [ ] Old display settings load sanely; no pinned shortcut is expected from 1.2.1 because that version had none.

## 10. 2.1.0 users, Void and power

- [ ] Onboarding asks for a Linux username; install Debian. The container card shows the user pill after its name. Terminal opens as that user (`id`, `pwd` = `/home/<user>`), `sudo -v` works, and Firefox/VS Code/Chromium launch.
- [ ] Switch the card pill to root: terminal and Open desktop use root; switch back to the user: they use the user. The choice persists after reopening the app.
- [ ] If the global user does not exist in a container, the pill offers Create <name>; choosing it creates the user and then actions use it.
- [ ] New Linux user (menu and pill) creates a second account with its own home and optional password; both users appear in the pill and each opens a terminal as itself (`id -u`, `pwd`).
- [ ] Set Linux password with a real password on openSUSE Leap/Tumbleweed, Fedora and Void. `sudo -v` prompts for that user's password (not root's) and accepts it; `sudo dnf update` / `sudo zypper ref` / `sudo xbps-install -S` works after the prompt. On Fedora, `ls -l /usr/bin/sudo` shows 4755 after provisioning, and a normal user can run it (the execute-only 4111 package mode is the reason only root worked).
- [ ] Set Linux password with blank fields: sudo runs without a prompt. A failed password write reports the real reason and never claims success.
- [ ] With root selected, Set Linux password explains that root's password is not managed and offers New Linux user; it no longer says "choose a Linux user" after choosing root.
- [ ] Repair user & sudo on an older container fixes sudo without recreating the container; Reset recreates the recorded user and its home.
- [ ] Desktop install (root) then Open desktop runs as the user; XFCE panel, audio and clipboard work; fonts are visible.
- [ ] Apps list has no Web Browser / File Manager / Terminal Emulator exo-open stubs; Firefox, Thunar and the real terminal remain.
- [ ] Void glibc and musl install from Home; terminal opens; XFCE install on Void succeeds under login, with no XBPS ENOENT.
- [ ] Long-press the app icon: Terminal <container> and (when a desktop is installed) Desktop <container> shortcuts work, have different icons, and survive cold start.
- [ ] Upload a 300 MB file from Files (both the empty-state button and the FAB→modal path): a real MB/% progress dialog appears, the finished file has the same size, and the app does not hang or get killed.
- [ ] Pinned app shortcut opens the app normally, then the display; once the display window is up, the app's own screen goes away and the display keeps running. Closing the display returns to the launcher; the app icon or the notification brings the app back.
- [ ] Notification Keep awake toggles and survives background; Settings → Battery optimization shows exempt/optimized and opens Android's request.
- [ ] Re-run the earlier install/minimize, Ubuntu/Epiphany, Falkon and settings rows.

## 11. 2.1.1 display settings, shortcuts and desktop truth

- [ ] With no display open, set Display resolution mode to Scaled and Display scale to 150%, then open a display: it is scaled. No force-close is needed.
- [ ] Repeat while another display is still running: the new display is scaled too.
- [ ] Change the scale from inside the app while a display window is open: the display updates.
- [ ] Pinned app shortcut and the launcher's Desktop <container> action: the app opens, the display comes up, the app's screen disappears, and the display keeps running after the app screen is gone. Opening a desktop by tapping inside the app keeps the app open.
- [ ] After the app screen is gone, the notification's Open display reopens the window, Keep awake still works, and Exit stops everything.
- [ ] Install XFCE, then Reset the container: the card says Install desktop, not Open desktop. Install XFCE again: the card says Open desktop and the desktop starts.
- [ ] Remove XFCE inside the container (`apt remove xfce4-session`) after installing it through the app: the card says Install desktop.
- [ ] Register a custom desktop whose start command is not installed, then open it: the Failed row says "<command> is not installed in <container>".
- [ ] Restore an older backup over a container: the card reflects what the restored container really has.
- [ ] Dark mode: primary buttons (Install desktop, Install, Search, container card) use the deeper brand blue, not the old light blue; light mode keeps the navy.

Device: ____________________  Android: ______  Result: PASS / FAIL

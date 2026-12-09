# Testing 1.3.0

Manual test pass for the Android build. Work top to bottom; each item is
`action -> expected`. Tick the box when it behaves as written; note the device
and Android version at the end.

Device: ____________________  Android: ______  Build: 1.3.0 (build 6)

---

## 0. Home and containers

- [ ] Fresh install, no containers: hero, "No containers yet" card, one banner, then Install/Search.
- [ ] Install Alpine from a popular tile: the confirm dialog appears, then progress; the container appears **above** the banner.
- [ ] The popular-distro list ends with one banner after Debian (before the install log area).
- [ ] Search Docker Hub with limit 25, 50 and 100. Results sit under the bar, one banner after every 5th result.
- [ ] A search with no hits shows exactly one banner.
- [ ] Install with a non-host architecture (for example `linux/amd64` on ARM). The container boots; emulated is slow but works.
- [ ] Container card: primary action, App window, the terminal icon, and ⋯. The menu has Rename, Backup snapshot (gzip and zstd), Restore, Copy a path, Sync folder, Browse files, Inspect, Run command, Reset and Remove.
- [ ] A fresh command-line container shows **Command-line container**; the main button is **Install desktop**, with **App window** beside it. Nothing asks for a desktop on first open.
- [ ] Install desktop offers exactly **XFCE** and **LXQt**; a 4 GB phone marks LXQt **Recommended**, a larger phone marks XFCE. No warning or minimum-RAM text.
- [ ] Install shows a background job with the live log and Stop; Home shows the stacked job card, and leaving and reopening the app resumes the dialog/log.
- [ ] An installed desktop shows **Desktop installed: XFCE/LXQt**; Open starts it (and resumes that desktop if it is already running, not an unrelated app display), with App window still beside it.
- [ ] Install a desktop manually in a shell (for example `i3`), then **Use another desktop…**, enter its name and start command, and Register. Home immediately shows **Open desktop**; the Running row says Desktop and offers Open desktop.
- [ ] Delete that custom desktop: the confirm appears, the recipe disappears, and Home returns to **Install desktop** without a stale installed label.
- [ ] Fresh Alpine shell: `uname -a` runs with no `dbus-run-session: not found`.
- [ ] Arch test: in an Arch container, `pacman -Sy` completes (no seccomp or sandbox-user failure), and `pacman -S nano` then works.
- [ ] Arch hint: one line under the install bar reads "Host runs at full speed; other architectures use an emulator and may be slower."

## 1. Terminal

- [ ] Open a shell: the prompt renders and the extra keys work (ESC, TAB, CTRL, ALT, arrows).
- [ ] CTRL and ALT stay sticky for exactly one key.
- [ ] Menu: Clear, Copy full output, Search, Zoom, theme cycle. Pick Dracula.
- [ ] Settings shows Dracula under Terminal defaults after that change.
- [ ] **Theme default**: with the app in dark mode, a new shell starts with Dracula. Switch the app to light, the next shell starts with Colab Light. An explicitly chosen theme always wins.
- [ ] "Start X display" from a shell, then type `xterm` in that same shell. The window appears in the viewer and `echo $DISPLAY` is set.
- [ ] **Scaling parity**: the bare display from "Start X display" is letterboxed to fit the screen, same as an app display.
- [ ] Shell with options: the user list comes from the container. `-u kiri` on Alpine answers "no user 'kiri' in alpine. It defines: ..." and no session starts.
- [ ] A missing work dir, a missing bind host and a non-executable emulator path each show a readable message and start nothing.

## 2. Display sheet

- [ ] App window from a container card: ONE sheet opens with NO App | Desktop switch and NO "Install a desktop" tile.
- [ ] Status line, the command cell, display number, screen options, audio options and Run as / advanced. Presets live on the Display tab, not duplicated here.
- [ ] Type `xterm` and press play. The display starts, OUTPUT streams, the viewer appears, Back returns to the app.
- [ ] Save a preset with a 60-character name twice: only one entry remains.
- [ ] Type in Run as / advanced, close and reopen the sheet: the text is still there.
- [ ] Pick display `:1` and start: the session key is `container:1`. Starting again answers "a display is already starting. Wait a moment".

## 3. Display tab

- [ ] Section order: **Distros** (one card per container with App window), one banner, then **Apps** LAST.
- [ ] Apps shows the detected apps of every container, each with its container name, a home-screen pin and the saved presets (also pinnable). There is no per-app sandbox checkbox.
- [ ] **Refresh**: tap the refresh icon next to Apps; a spinner appears and an app installed meanwhile shows up without restarting the app.
- [ ] **Container scope**: a preset saved for debian does not appear as a fedora preset.
- [ ] **No-sandbox environment**: a detected Chromium/Electron app (for example ZCode or VS Code) starts from the desktop menu with no per-app flag and no sandbox error; Firefox starts too.
- [ ] Tap a detected app: it starts on the right container's display.
- [ ] A running display appears under Running displays with Open, Stop and the menu. Stop shows "stopping..." then the row disappears within 3 seconds.
- [ ] **Multi-display**: with `:0` running, tap "App window" on the same container. The sheet opens (does NOT resume `:0`). Pick `:1` and start. Two displays run simultaneously.
- [ ] **Kill**: Stop on `:0` kills it. Then start a new app immediately; no "a display is already starting" error.
- [ ] Kill the X server from a shell (`pkill -f CmdEntryPoint`): the row turns into Failed with a reason plus Retry and Dismiss, and the native window shows the disconnected screen.
- [ ] Reopen the app while the foreground service kept it alive: the running display is still listed.

## 4. Files

- [ ] Browse `/` and `/root`; upload a file, download it, zip a folder.
- [ ] Preview a text file in monospace and an image inline. A very large file shows a truncated preview (no hang).
- [ ] Preview an executable script: the dialog shows three buttons (Run, Display, Terminal) and the file. Tap Run: the command cell opens with the file's folder as Working dir and output streams; Stop kills it.
- [ ] Preview a binary file (for example `/usr/bin/ls`): no garbage. A card shows the type and size, and the three run buttons are there.
- [ ] The filter is the house SearchBar and filters as you type.
- [ ] The banner sits at the very top and the file list reaches the bottom edge, with no dead space under the banner.
- [ ] The FAB modal is fully contained: nothing overflows outside the dialog bounds.

## 5. Settings

- [ ] Theme Light, Dark and System switch instantly and persist.
- [ ] Display defaults work inline and persist across a reopen: change Native/Automatic, fullscreen, touch mode, a slider and the mic switch, close Settings, reopen: every value is the same, and a running display applied them live.
- [ ] Advanced display options include "Forward guest notifications" (default on).
- [ ] Notifications shows Allowed or Blocked; Blocked opens Android settings.
- [ ] Privacy and Ads shows Personalized or Non-personalized; ads still serve in both states.
- [ ] Running processes lists sessions with "N guest process(es), signal:", a signal pill, per-row stop and Stop all.
- [ ] Build and push: the architecture list matches the app's derived list (host reads `host (aarch64)` on a 64-bit phone).
- [ ] Environment Probe shows passed or check; tapping opens the detail.
- [ ] Default environment: add `FOO=bar` and Save; a new shell prints it with `echo $FOO`.
- [ ] Debugging output shows the last 20 lines inline, Copy works, Clear empties it, and Full log opens the dialog with up to 500 lines.
- [ ] Debugging output → Report on GitHub copies the log and opens the issue tracker; Help → "Report a problem on GitHub" copies the diagnostics and opens it; a display's Logs dialog has Copy log and Report on GitHub; the Developer card has Report.
- [ ] Storage shows the total with "containers X · OCI cache Y"; Sweep, Clear build cache, Clear app cache and Clear all cache each confirm first.
- [ ] Narrow screen or split view: Terminal defaults, Notifications, Privacy, Running processes, Storage rows and the About rows all drop **under** the title.
- [ ] About: version row opens release notes; Contact, Rate, More apps and Source open externally; Diagnostics opens in the app; Privacy and Terms open; Exit confirms.

## 6. Background and lifecycle

- [ ] Start a display, press Home and wait two minutes. The notification persists and the display is still running on return.
- [ ] Exit from the notification stops shells and displays.
- [ ] **Notification tap**: with a display running in the background while you are in the Terminal tab, tap the persistent notification. The display comes to the front without leaving the terminal first.

## 7. Updates

- [ ] About shows "Version 1.3.0 · build 6 · Flet 1.1.4", or "Update available · tap to view" when the feed is ahead.
- [ ] The GitHub release for the tag carries the changelog bullets as a proper Markdown list.

## 8. Native display window

- [ ] Starting a display opens a real Android Activity (no WebView): the guest app or desktop renders natively.
- [ ] **Two-finger drag** scrolls inside the guest app. **One finger** drags the mouse. **Pinch** zooms.
- [ ] The on-screen keyboard opens from the window's own toolbar; typing reaches the guest app with autocorrect.
- [ ] **Display defaults** in Settings and the screen options in the App window sheet show every Termux:X11 option: resolution mode/scale/exact/custom, filtering, stretch, PiP, fullscreen, screen orientation, cutout, idle timeout, touch mode, pointer capture/transform/speed, stylus, keyboard, extra keys, user actions and clipboard. Changes apply to the running display immediately, and after closing and reopening Settings the same values are still selected.
- [ ] **Native resolution**: with Native/Automatic, the display fills the current window in portrait, landscape, split-screen, freeform and fullscreen; rotating or resizing follows. Exact/Custom intentionally fix a resolution and use Letterbox/Stretch.
- [ ] **Native Preferences** (from a Running row): the ActionBar title and the whole list sit inside the status/navigation bars — nothing under the clock or past the gesture bar — and every category scrolls to its last row.
- [ ] **Accessibility action**: Settings → Display defaults has "Android accessibility settings", and enabling "Enable Accessibility service automatically" without WRITE_SECURE_SETTINGS shows the ADB explanation instead of silently failing.
- [ ] **Clipboard**: copy in the guest, paste in an Android app; copy in Android, paste in the guest.
- [ ] **Close the native window**: the desktop, guest apps and audio keep running. Tap the persistent notification (or its **Open** action), or the Running row's **Open**: the same window returns with its state.
- [ ] **Close the app**: swipe the Flet app away from recents (not Exit). The notification stays. Tap it: the native display reopens where it was. Reopen the app: the Running row still lists the session.
- [ ] **Stop**: the Running row's Stop (or the notification's Exit) kills the X server and the guest tree; the Running row disappears.
- [ ] **Mic**: the mic is on when the display starts (Settings → Display defaults → Microphone when the display starts, default on); Android asks for RECORD_AUDIO before the display starts. A recording app inside sees the source immediately. Toggle it off and on from the notification action or the Running row: turning it on always asks for the grant first; deny leaves it off with an honest snack.
- [ ] **Permission retry**: deny the microphone once, close the display, start again: the app asks again rather than reusing the denial.
- [ ] **Pinned shortcut**: pin a detected app (for example ZCode) from Apps; Android adds its real icon. Tap the pinned shortcut cold (app not running) and warm (app already open): one display starts with the same command and the global proot compatibility environment. Remove the container, tap the shortcut: "This Linux was removed" and no crash.
- [ ] **Multiple windows**: start a second display; it opens its own window and both keep running.

## 9. Guest notifications

- [ ] In a display, make a guest app raise a notification (for example a browser asking for permission). An Android notification appears with the app name and text.
- [ ] Turn "Forward guest notifications" off and repeat: no Android notification appears.

## 10. Regressions

- [ ] Every button uses the compact house pill; every toggle is the small switch.
- [ ] Every search is the glass SearchBar, never a boxed input.
- [ ] Banners: after the Home distro list, between Distros and Apps on the Display tab, and after every fifth preset. Never as the very last element.
- [ ] Cold start: open the app and go straight to Display. Cards show readiness instantly (the 1-hour probe cache).
- [ ] All em dashes removed from user-visible text.
- [ ] Play Console device support: the new build declares microphone, touchscreen and leanback as not required (no 18-device drop like 1.2.0).

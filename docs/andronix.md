# Andronix (real app) research reference

**Purpose:** Maintainer reference for the real Andronix product (north star for UX/capability comparison), not a code-change spec.  
**Date researched:** 2026-12-08  
**Research method:** Official Andronix site/docs (WebFetch), Play Store listing snippets, APKPure listing snippet, GitHub API/raw README/DESIGN metadata for `AndronixApp/AndronixOrigin` and `AndronixApp/andronix`, and local project context (`README.md`, `docs/architecture.md`). No APK binary was downloaded/executed (see APK inspection section).  
**Label key:** `[verified]` = directly observed in official docs/site/repo metadata/source disclosure/screenshots/listing text fetched during this research; `[reported]` = third-party/user-report signal not directly confirmed by first-party docs; `[inferred]` = reasoning from verified evidence.

---

## 1. Product identity

| Field | Finding | Evidence / label |
|---|---|---|
| Product name (current marketing) | "Andronix - Linux on Android" / "Andronix: Run Linux on Android without Root" | [verified] Play Store title and andronix.app homepage title/content (https://play.google.com/store/apps/details?id=studio.com.techriz.andronix&hl=en-CA, https://andronix.app/) |
| Android package (Play Store app) | `studio.com.techriz.andronix` (this is the Play Store app ID; the prompt's `com.andronix.app` is the website domain, not the Android package) | [verified] Play Store URL uses `id=studio.com.techriz.andronix`; APKPure page URL/path also uses `studio.com.techriz.andronix` (https://apkpure.net/andronix-linux-on-android/studio.com.techriz.andronix). [inferred] `com.andronix.app` in prompt is likely a domain confusion. |
| Developer / publisher | "Andronix Apps" (Play listing/APKPure) / "Andronix App" GitHub org; website footer says "Andronix Apps, Operated by Amita Shukla, support@andronix.app" | [verified] APKPure listing text shows "by Andronix Apps" (https://apkpure.net/andronix-linux-on-android/studio.com.techriz.andronix); Andronix site footer (https://andronix.app/) |
| Official website | https://andronix.app/ | [verified] fetched |
| Official docs | https://docs.andronix.app/ (current docs labeled "Andronix 10.1 / App 10.1"; also has "App 10.0" and "App 8.x (Classic)"/Pre-2.0 archive sections in navigation) | [verified] docs home/navigation (https://docs.andronix.app/) |
| GitHub org | https://github.com/AndronixApp (2.2k followers shown on org page snippet) | [verified] GitHub org page snippet via DDG extract (https://github.com/AndronixApp) |
| Current version (observed during research, late 2025/early 2026 context in prompt; actual observed 2026-12-08) | APKPure listing showed `Version 10.2.5` in page metadata snippet (`"softwareVersion":"10.2.5"` observed in extracted text) and recent download pages for 10.1.1/10.1.2/10.1.9 dated Oct-Nov 2026; Play Store "Updated on" not reliably extractable via static fetch. | [verified] APKPure page snippet included `"softwareVersion":"10.2.5"` (https://apkpure.net/andronix-linux-on-android/studio.com.techriz.andronix). [reported] APKPure version pages for 10.1.1/10.1.2/10.1.9 (https://apkpure.net/.../download, https://apkpure.com/.../10.1.2, https://apkpure.com/.../10.1.9). |
| App generation / branding | "Andronix 10.1" / "Andronix 2.0" terminology appears: docs say "for app 10.1 (Andronix 2.0)"; website banner says "New Andronix 10.1 is here..." | [verified] docs home and what-is-andronix (https://docs.andronix.app/, https://docs.andronix.app/start-here/what-is-andronix), site banner (https://andronix.app/) |
| Pricing model | Free base app + paid Modded OS editions/pass; "Andronix Premium" mentioned in old README; current site shows Modded Pass $4.49 (regional pricing/discounts) and Andronix Complete bundle (Modded Pass + Premium) with sale pricing; per-edition $2.99 shown on site. | [verified] site pricing/modded sections (https://andronix.app/, https://andronix.app/products/modded-os, https://docs.andronix.app/modded-os/modded-os). [verified] "Andronix Premium" mentioned in AndronixOrigin master README (https://raw.githubusercontent.com/AndronixApp/AndronixOrigin/master/README.md). |
| Modded OS IAPs / products | Modded 2.0 lineup: Ubuntu XFCE 26.04 LTS, Ubuntu KDE 26.04 LTS, Debian XFCE 13, Manjaro XFCE ARM, Kali Linux XFCE rolling. Modded Pass (all 5) and Andronix Complete (Modded Pass + Premium). Classic modded editions (Ubuntu XFCE 22.04, Ubuntu KDE 18.04, Manjaro XFCE v19, Debian XFCE v10) are "Archived — yours to keep" for past buyers, not sold anymore. | [verified] docs modded-os page (https://docs.andronix.app/modded-os/modded-os) |
| Free vs paid scope | Free: all distros and desktops listed, backups/developer packs/updates included (per site). Paid: Modded OS themed/preconfigured images and Premium perks (exact Premium perk set not fully detailed on fetched pages except bundle mention). | [verified] "Nine distros. All free" + "Every distro and every desktop is free..." (https://andronix.app/). [inferred] Premium perks beyond bundle are not fully documented in fetched pages. |

### Notes on naming / identity confusion

- **Real product north star:** The Play Store app (`studio.com.techriz.andronix`, marketed as Andronix 10.x / 10.1) is the real Andronix app. [verified] Play Store/docs/site.
- **AndronixOrigin is not the app:** It is the open-source installer/script/backend repo historically used by the app/Termux flow; repo description says "Andronix: Linux distros on Android without root (Termux + proot), with desktops in Termux:X11. App 8.x scripts are on the master branch." [verified] GitHub API repo description (https://api.github.com/repos/AndronixApp/AndronixOrigin).
- **Andronix 2.0 installer repo:** `AndronixApp/andronix` (Go-based installer, newer) is the installer behind app 10 / Andronix 2.0 and can also be used standalone in Termux. [verified] README (https://raw.githubusercontent.com/AndronixApp/andronix/main/README.md).

---

## 2. Official docs/site pages reviewed (coverage map)

| Page | What it confirms | Label |
|---|---|---|
| https://andronix.app/ | Product positioning, "Linux in the app", no root/no commands, distros/desktops, Modded OS, pricing claims, 10.1 banner | [verified] |
| https://docs.andronix.app/ | Docs structure for App 10.1; sections for install, desktop, use, modded, troubleshooting, reference, Termux (older phones) | [verified] |
| https://docs.andronix.app/start-here/what-is-andronix | App installs/runs distro itself; uses proot; no root; Termux fallback for older devices | [verified] |
| https://docs.andronix.app/start-here/requirements | arm64 + Android 8+ for Linux-in-app; Android 7/other arch fallback to Termux; self-check; storage/RAM guidance | [verified] |
| https://docs.andronix.app/install/in-the-app | Step-by-step install flow, user setup, progress, notification, cancel, open desktop, later starts, add desktop later | [verified] |
| https://docs.andronix.app/install/standalone-and-termux | In-app vs Termux comparison, side-by-side coexistence, Run Linux setting, move distro from Termux into app | [verified] |
| https://docs.andronix.app/desktop/in-the-app | Toolbar, keyboard/extra keys, mouse modes, hardware keyboard/mouse, full screen, desktop size, VNC display :2 | [verified] |
| https://docs.andronix.app/desktop/tablets | Tablet/foldable rail/two-pane home, desktop size modes, folding/rotating, tabletop mode | [verified] |
| https://docs.andronix.app/use/your-linux | Home "Your Linux" management, start/open/stop, ⋮ menu, notification controls, keep-running prompt | [verified] |
| https://docs.andronix.app/use/shortcuts | Add Linux app to Android home screen, launcher fallback, removed-distro shortcut behavior | [verified] |
| https://docs.andronix.app/use/sound | Built-in sound, mute locations, no microphone yet, VNC sound caveat | [verified] |
| https://docs.andronix.app/use/gpu | Experimental GPU acceleration (VirGL), off by default, zero-copy fullscreen path, tested devices/benchmarks | [verified] |
| https://docs.andronix.app/reference/settings | Linux settings: Run Linux, Android files in Linux, GPU acceleration, auto problem reports; other settings | [verified] |
| https://docs.andronix.app/reference/limitations | PRoot/Android limits, no root-only hardware hacks, no SNAP/Docker/Flatpak, no mic, one distro at a time, SSH not supported in 10.1, VNC uses display 2 | [verified] |
| https://docs.andronix.app/troubleshooting/in-the-app | Known limits, common problems, password reset flow, report problem flow | [verified] |
| https://docs.andronix.app/modded-os/modded-os | Modded 2.0 lineup/pricing/ownership model/classic editions | [verified] |
| https://docs.andronix.app/miscellaneous/source-code | Open-source components used for Linux-in-app runtime: libproot/libproot-loader, libtalloc, libandroid-shmem, libvirgl, libepoxy, libandronix, libandronixpresent; versions/licenses/source-offer | [verified] |

---

## 3. Actual UX flow (paid/real 10.x app, as documented)

### 3.1 First launch / entry

- User installs Andronix from Google Play. [verified] install docs/site (https://docs.andronix.app/install/in-the-app, https://andronix.app/).
- Home shows "Install Linux" / "Linux distros" entry and later "Your Linux" list. [verified] install/your-linux docs (https://docs.andronix.app/install/in-the-app, https://docs.andronix.app/use/your-linux).
- On first use, app runs a short self-check (~0.1s) to determine if Linux can run inside app on device; reruns after app update. [verified] requirements (https://docs.andronix.app/start-here/requirements).
- If device unsupported for in-app mode (non-arm64 main CPU, Android 7, failed self-check, paused/disabled rollout), app explains reason and uses Termux path instead. [verified] requirements.

### 3.2 Distro picker / install wizard

Step-by-step flow (in-app): [verified] https://docs.andronix.app/install/in-the-app
1. **Open Linux distros:** Home -> Install Linux -> Linux distros.
2. **Pick distro and desktop:** choose distro, then "Desktop Environment" or "Command line only (no desktop)", then desktop (XFCE/LXQt/MATE/KDE Plasma). KDE warns/needs ~4GB RAM.
3. **Set up user:** username + password (>=4 chars); root locked; `sudo` used (Void/Manjaro caveats). Time zone and keyboard layout passed to distro.
4. **Wait for install:** progress steps shown (check device, download/unpack distro, install desktop/browser, set up user). Usually 5-30 min depending on device/network. Install continues if user leaves app; Android notification shows step/time left/cancel.
5. **Completion:** "Debian is ready" (distro-specific) with "Open the desktop" or "Open the terminal".

### 3.3 Install progress / notifications / cancellation

- Foreground progress UI shows step list and bytes/progress during download. [verified] install doc.
- Background notification: "Installing Debian" (distro name) with step, time left, Cancel; tap returns to app. On Android 13+ asks notification permission. [verified] install doc.
- Cancel flow: tap Cancel/Back then Stop; can restart later. [verified] install doc.
- Failure UI gives reason (e.g., not enough space/no connection) and actions "Try again" / "Report a problem"; notification also offers Try again / Send report. [verified] install doc + troubleshooting.

### 3.4 Terminal experience

- Command-line-only installs open in Andronix's own terminal. [verified] install/your-linux docs.
- Terminal button opens Andronix's own terminal for that distro from Home row/menu. [verified] your-linux doc.
- Password typing shows nothing (normal Linux TTY behavior) documented. [verified] troubleshooting.
- `Reset Linux password` (Andronix 10.2.3+) opens terminal as root to set new password without reinstall. [verified] your-linux/troubleshooting.

### 3.5 Desktop/DE install and launch

- Desktop can be selected during install or added later via Home -> ⋮ -> "Add a desktop" (XFCE/LXQt/MATE/KDE Plasma). Files/apps stay; distro stops while desktop added. Modded OS already has desktop. [verified] install/your-linux docs.
- Launch: tap distro row to open desktop. First start can take a minute; loading screen shows "Starting Linux / Starting the desktop / Almost ready". Later starts take a few seconds. [verified] install doc.
- Desktop opens in the Andronix app's own screen (not Termux:X11 in in-app mode). [verified] what-is-andronix/install/standalone-vs-termux.
- One distro runs at a time; opening another asks to stop running one first. [verified] install/your-linux.

### 3.6 Desktop presenter/display UX (in-app)

- Floating toolbar over desktop, draggable by grip. [verified] desktop-in-app.
- Toolbar controls: keyboard, Esc/Tab, Ctrl/Alt/Shift sticky/locked modifiers, arrows, mouse mode, fit-to-screen (when zoomed), mute/unmute (when sound), full screen/exit full screen, desktop size, stop, hide toolbar. [verified] desktop-in-app.
- On narrow screens keys scroll; grip/Stop/Hide remain visible. [verified] desktop-in-app.
- Full screen hides Android bars and toolbar; swipe down from top edge reveals toolbar temporarily. [verified] desktop-in-app.
- Mouse modes: Direct touch (default, long-press right-click) and Touchpad (pointer, tap click, two-finger scroll/right-click, double-tap-hold drag). App remembers choice. [verified] desktop-in-app.
- Gestures in both modes: quick two-finger tap right-click, two-finger drag scroll, pinch zoom. [verified] desktop-in-app.
- Hardware keyboard: toolbar hides on-screen key buttons not needed; Linux receives keys including F1-F12/Meta/Ctrl/Alt combos; Android keeps Back/Home/Recents/system shortcuts. Shortcuts: Ctrl+Alt+F toggles full screen; Ctrl+Alt+Backspace shows toolbar in full screen. [verified] desktop-in-app.
- Hardware mouse: normal mouse behavior; Android pointer hidden over desktop and Linux draws its own. In full screen mouse captured; Ctrl+Alt releases. [verified] desktop-in-app.
- Copy/paste both ways: Linux clipboard to Android immediately; Android clipboard reaches Linux when returning to desktop. [verified] desktop-in-app.
- Keyboard: phone keyboard opens with extra key row (Esc/Tab/Ctrl/Alt/Shift / - arrows). Gesture typing/autocorrect work in Linux apps. [verified] desktop-in-app.

### 3.7 Session management / backgrounding / notifications

- Leaving desktop (Back) keeps Linux running in background with notification; reopen from Home or notification. [verified] install/your-linux.
- "Linux is running" notification shows uptime and approx memory usage; buttons include Open terminal, Stop, and Mute/Open desktop depending on state. Stop in notification stops desktop/terminal/any install immediately without asking. [verified] your-linux.
- "Keep Linux running" prompt asks to disable battery optimization for Andronix to reduce Android background kills. If killed, "Android stopped Debian" notification appears with start/why actions. [verified] your-linux.
- One distro at a time. [verified] multiple pages.

### 3.8 Settings screens (Linux-relevant)

Settings > Linux (when supported/used): [verified] https://docs.andronix.app/reference/settings
- **Run Linux:** In the app / In Termux (only affects new installs; existing stay).
- **Android files in Linux:** shared folders/import/Linux home in Files app.
- **GPU acceleration (Experimental):** off by default; applies from next desktop start; auto-turns off if desktop stays black.
- **Send problem reports automatically:** off until user chooses Always; sends error/logs with personal details hidden.

Other settings: Saved commands (old Andronix Commands), Notifications & privacy > Share usage analytics (also controls installer usage data for Linux-in-app), About > Linux in the app (open-source components/licenses/source links). [verified] settings.

Per-distro controls (Home ⋮ / details pane): Open terminal, Add an app to home screen, Start/Turn off safe mode, Desktop size, Add a desktop (CLI-only distros), Reset Linux password, Remove. [verified] your-linux.

### 3.9 Desktop size / display adaptation

- Desktop size options per distro: Standard (720 lines, fastest, phone default), Sharp (1080, tablet/unfolded default), Native (every screen pixel, sharpest/slowest). [verified] tablets doc.
- Change via toolbar Desktop size button, Home ⋮ > Desktop size, or details pane. Running desktop changes at once; text size catches up next start; on phone larger-than-current may apply next start. [verified] tablets doc.
- Folding/rotating resizes desktop to fill screen (including cover screen); apps keep running. [verified] tablets doc.
- Tabletop mode (half-open foldable): desktop moves to top half, bottom half becomes touchpad + extra keys + controls. [verified] tablets doc.

### 3.10 VNC / external display use

- In-app desktop uses display 1; for remote computer access start second desktop over VNC on display 2: `vncserver-start 1280x720 2 --lan`. [verified] desktop-in-app.
- VNC password prompted if not set (6-8 chars). Connect via VNC viewer to phone IP:2 (port 5902). Sound from that VNC desktop plays on phone, not computer, only while app desktop running. Stop with `vncserver-stop 2`. Security warning for `--lan`. [verified] desktop-in-app.

---
## 4. Architecture (as far as can be verified)

### 4.1 High-level architecture by app generation

| Generation | What runs where | Termux needed? | Evidence / label |
|---|---|---|---|
| Andronix 10.1 / App 10 (Andronix 2.0) "Linux in the app" mode | Andronix app installs and runs distro itself; desktop opens in app's own screen with sound. Uses built-in proot; no other app needed. | No (for supported devices/mode) | [verified] what-is-andronix, install-in-app, standalone-vs-termux (https://docs.andronix.app/start-here/what-is-andronix, https://docs.andronix.app/install/in-the-app, https://docs.andronix.app/install/standalone-and-termux) |
| Andronix 10.x on unsupported devices / user-selected Termux mode | New installs can be directed to Termux; existing Termux distros remain. App can copy command for Termux workflows / coexist. | Yes | [verified] requirements + standalone-vs-termux |
| Andronix 8.x / "Classic" (legacy) | App acted as installer/UI that generated commands/scripts; user ran them in Termux; desktop via VNC or Termux:X11 flow depending era/docs. AndronixOrigin master branch contains scripts for app 8.x and older. | Yes | [verified] AndronixOrigin repo description/README/API metadata (https://api.github.com/repos/AndronixApp/AndronixOrigin, https://raw.githubusercontent.com/AndronixApp/AndronixOrigin/master/README.md); docs say old app used installer/VNC/Andronix Commands and is archived under v8 (https://docs.andronix.app/start-here/what-is-andronix) |
| Andronix 2.0 installer (`andronix` Go binary, Termux-side) | Standalone installer CLI in Termux; also behind app 10 flow for Termux-based installs. Uses proot, downloads rootfs, starts desktop via Termux:X11 or VNC. | Yes (Termux environment) | [verified] AndronixApp/andronix README (https://raw.githubusercontent.com/AndronixApp/andronix/main/README.md) |

### 4.2 Verified components disclosed by Andronix (Linux-in-app runtime)

The docs "Open-Source Components of the App" page (for Andronix 10.1 / release context shown) discloses these native libraries/components used to run Linux without Termux: [verified] https://docs.andronix.app/miscellaneous/source-code

| Library/component | Version (as listed on page) | License | Notes |
|---|---:|---|---|
| `libproot.so`, `libproot-loader.so` | proot (Termux fork) 5.1.107.96 | GPL-2.0 | PRoot runtime/loader present in app |
| `libtalloc.so` | 2.5.0 | LGPL-3.0-or-later | Separate shared library loaded at runtime by proot (not linked into it) |
| libandroid-shmem (inside `libproot.so`) | 0.7 | BSD-3-Clause | Bundled inside proot build |
| `libvirgl.so` | virglrenderer 1.3.0 (with Android patch) + libepoxy 1.5.10 | MIT | Used for GPU acceleration path (VirGL) |
| `libandronix.so`, `libandronixpresent.so` | (not versioned on page) | "Andronix's own license" | Proprietary/Andronix-owned components; names suggest core runtime + presenter/display |

Additional verified source-build disclosure: [verified] same page
- Release `standalone-2.1.0` (Andronix 10.1) contains unmodified source archives for proot/talloc/libandroid-shmem, virglrenderer+libepoxy archives and `virglrenderer-android.patch`, SHA256SUMS, build.json, license texts.
- Build scripts in repo `AndronixApp/andronix` under `standalone/` folder at release tag; README claims reproducible build.
- 10.1 beta (10.1.0-beta17) corresponds to release `standalone-2.1.0-dev26` files.
- Written GPL/LGPL source offer for 3 years after last distribution.

### 4.3 What can be inferred (carefully)

- **Presenter is likely proprietary/native:** Presence of `libandronixpresent.so` (Andronix's own license) strongly suggests the in-app desktop presenter/render/input bridge is proprietary/native. [inferred] from component name + license label; no public source linked.
- **Display stack is not documented as Termux:X11 in in-app mode:** Docs consistently say "desktop opens in the Andronix app" and contrast with Termux mode where Termux:X11 is used. The in-app mode likely uses an embedded presenter (possibly X server/viewer bridge implemented in proprietary libs) rather than launching Termux:X11 app. [inferred] from docs contrast; [verified] contrast only.
- **PRoot-based userspace virtualization remains central:** Both legacy and 10.x modes are PRoot-based (no root). [verified] docs/readmes.
- **VirGL used for experimental GPU acceleration:** `libvirgl.so` + GPU docs mention VirGL/Mesa and `virgl` renderer string. [verified].
- **No evidence of embedded "bionic Linux runtime replacing proot"** was found in official docs; docs still describe proot and disclose proot libs. The prompt's question "does paid 10.x run its own embedded Linux runtime (no Termux needed)?" is answered as: it runs Linux-in-app without Termux, but the disclosed runtime is still proot-based, not a non-proot bionic runtime. [verified] proot disclosure; [inferred] no non-proot runtime.

### 4.4 APK inspection status (required)

**No APK was downloaded or inspected in this run.** [verified] (process constraint / no successful APK download)

Reasons/constraints:
- Direct APK download endpoints from APKPure/APKMirror were not reliably discoverable via static fetch in this environment; DDG search tool had one error for an APK-specific query and web pages returned anti-bot/JS-heavy content in some cases. [verified] tool outputs.
- Rule followed: no executable payloads from APK were run; if downloaded, it would have been unzipped/listed only in a temp dir outside repo. [verified].

#### What should be inspected when APK is available (procedure)

Use a fresh temp dir (untrusted data) and do not execute anything from it:
```bash
mkdir -p /tmp/andronix-apk-inspect && cd /tmp/andronix-apk-inspect
# download APK (manual/verified source) to ./andronix.apk
sha256sum andronix.apk
unzip -l andronix.apk | head -n 200
unzip -l andronix.apk | rg 'lib/|classes.*dex|assets/|AndroidManifest.xml|META-INF'
mkdir -p extract && unzip -q andronix.apk -d extract
find extract/lib -maxdepth 3 -type f | sort
# strings / symbol hints (no execution)
strings -n 6 extract/lib/arm64-v8a/libandronixpresent.so | rg -i 'x11|wayland|vnc|surface|egl|gl|virgl|input|keyboard|clipboard|audio|pulse|termux|proot' | head
strings -n 6 extract/lib/arm64-v8a/libandronix.so | rg -i 'proot|rootfs|tar|bootstrap|display|session|notify|shortcut|widget|deeplink' | head
# manifest/components (use aapt/apkanalyzer if installed)
command -v aapt >/dev/null && aapt dump xmltree extract AndroidManifest.xml | head -n 200
command -v apkanalyzer >/dev/null && apkanalyzer manifest print andronix.apk | head -n 200
```
[verified] procedure is standard static inspection; [inferred] exact class/component names require APK.

#### APK inspection checklist (to fill later)

| Item | What to record |
|---|---|
| APK source / version / build | APKMirror/APKPure URL, versionName/versionCode, SHA256, ABI splits |
| Native libs per ABI | `libandronix.so`, `libandronixpresent.so`, `libproot.so`, `libproot-loader.so`, `libtalloc.so`, `libvirgl*.so`, libepoxy, audio libs, any X11/Wayland libs |
| DEX strings/classes | Activity/service names for desktop presenter, terminal, installer, notifications, shortcuts, widget providers, deep link handlers |
| Assets | rootfs/bootstrap scripts, proot binaries, fonts/xkb assets, desktop presets/icons, DB/migrations |
| Manifest | permissions (storage, notifications, foreground service, wake lock, microphone?), exported components, launcher shortcuts, app widgets, deep links/intents |
| Rendering approach | signs of SurfaceView/TextureView/EGL/native renderer/XWayland/VNC/RFB/WebView in strings/classes/resources |
| Background/session | foreground service types, wake locks, WorkManager/job services, notification channels |

---
## 5. Display/presenter capabilities (what maintainer cares about)

| Capability | Andronix (real 10.x in-app) | Evidence / label |
|---|---|---|
| Display type | Desktop opens in the Andronix app's own screen (in-app mode), not a WebView and not Termux:X11 app. | [verified] what-is-andronix / standalone-vs-termux / install-in-app. [inferred] not WebView based on "own screen/native-like presenter" and native libs; no explicit "no WebView" sentence found. |
| Fullscreen vs windowed | Full screen toggle in toolbar; hides Android bars and toolbar; swipe down from top edge reveals toolbar temporarily. | [verified] desktop-in-app |
| Portrait/landscape | Desktop resizes when rotating/folding/unfolding; fills screen it's on. | [verified] tablets doc |
| Split-screen / half-screen | No explicit "Android split-screen/multi-window" statement found in fetched docs. Tabletop mode is a foldable half-open layout (desktop top half, controls bottom half), not Android split-screen. | [reported/unknown for Android split-screen] no explicit doc found. [verified] tabletop mode exists (tablets doc). |
| Resolution / scaling | Desktop size modes Standard 720 / Sharp 1080 / Native (every screen pixel). Running desktop changes at once; text size catches up next start; on phone larger-than-current may apply next start. | [verified] tablets doc |
| Touch vs trackpad modes | Direct touch (default) and Touchpad mode; remembered. | [verified] desktop-in-app |
| Gestures | Direct touch long-press right-click; touchpad slide/tap/two-finger scroll/right-click/double-tap-hold drag; both modes quick two-finger tap right-click, two-finger drag scroll, pinch zoom. | [verified] desktop-in-app |
| On-screen keyboard / IME | Phone keyboard opens; extra key row (Esc/Tab/Ctrl/Alt/Shift / - arrows). Gesture typing and autocorrect work in Linux apps. | [verified] desktop-in-app |
| Extra keys | Toolbar has Esc/Tab/Ctrl/Alt/Shift/arrows and keyboard button; extra key row above phone keyboard; modifier tap=next key, long-press=locked. | [verified] desktop-in-app |
| Clipboard | Two-way: Linux copy -> Android clipboard immediately; Android copy -> reaches Linux when returning to desktop. | [verified] desktop-in-app |
| Audio | Built-in sound output via phone speakers/headphones; starts with app desktop; keeps playing when leaving app; ends when Linux stopped. Mute in toolbar and notification. No microphone yet. | [verified] sound doc, limitations, settings implications |
| Screenshots | No screenshot feature in presenter documented in fetched docs. (Android system screenshots still possible generally.) | [unknown] no explicit feature documented. [inferred] system screenshot likely works as normal Android app behavior. |
| Session persistence when app backgrounded / display closed | Back leaves desktop but Linux keeps running in background with notification; reopen from Home/notification. Android may kill background process; app shows "Android stopped ..." notification and keeps log. | [verified] install-in-app, your-linux, troubleshooting |
| Multiple simultaneous sessions | One distro runs at a time. VNC can start a second desktop on display 2 (separate VNC session) while app desktop uses display 1. | [verified] your-linux, desktop-in-app, limitations |
| PiP | No PiP mentioned in fetched docs. | [unknown] no evidence found in official docs/pages fetched. |
| External mouse/keyboard capture | Hardware mouse works; in full screen mouse captured, Ctrl+Alt releases. Hardware keyboard shortcuts supported (Ctrl+Alt+F full screen, Ctrl+Alt+Backspace show toolbar). | [verified] desktop-in-app |

---

## 6. Home screen presence / Android integration

| Integration | Status | Evidence / label |
|---|---|---|
| Dynamic app shortcuts / launcher shortcuts | Partially supported via "Add an app to the home screen" flow. If launcher can't add icons from apps, Andronix adds shortcut to its own icon (long-press Andronix icon to access). Exact ShortcutManager API usage not documented. | [verified] behavior in shortcuts doc (https://docs.andronix.app/use/shortcuts). [inferred] dynamic/pinned shortcut mechanism likely uses Android shortcut APIs. |
| Home screen pinned Linux app icons | Yes. User can pin a Linux app icon to Android home screen; tapping starts distro desktop if needed, opens desktop and starts app. | [verified] shortcuts doc |
| Widget | No widget documented in fetched docs/pages. | [unknown] no evidence found |
| Launcher integration details | Works through Android home-screen add flow; fallback to Andronix icon shortcuts when launcher doesn't support add-from-app. | [verified] shortcuts doc |
| Tasker / intent support | No Tasker plugin or public intent/deep-link API documented in fetched docs. | [unknown] no evidence found |
| Deep links | No user-facing deep link scheme documented. (Website has play/docs links only.) | [unknown] no evidence found |
| "Open shell / open desktop" style actions | Pinned shortcut can open a Linux app; "Terminal" option in picker opens Andronix's own terminal instead of desktop. Notification has Open terminal/Open desktop/Stop/Mute. | [verified] shortcuts + your-linux docs |

### Behavior details worth copying

- Shortcut picker shows distro apps with icons, searchable, and groups distro settings dialogs under "Desktop settings"; includes a Terminal entry. [verified] shortcuts doc.
- If another distro is running when launching shortcut, app asks to stop it first. [verified] shortcuts doc.
- Removing distro leaves Android icon behind (Android limitation) but shortcut becomes inert with message "This Linux was removed from Andronix." Reinstalling same distro restores function. [verified] shortcuts doc.

---

## 7. Icons and presets

| Question | Finding | Evidence / label |
|---|---|---|
| Does app show installed desktop apps as icons? | Yes, in the "Add an app to the home screen" picker (apps with icons, searchable). | [verified] shortcuts doc |
| Where do icons come from? | Not explicitly documented. | [inferred] likely parsed from Linux desktop entries / icon themes inside distro (common pattern; consistent with "distro's apps with their icons" wording) but not explicitly stated. |
| Are preset apps pinned to Android home screen automatically? | No evidence of automatic pinning. User initiates add-to-home-screen flow. | [inferred] from documented manual flow; [unknown] no auto-pin feature documented. |
| Per-app settings gear? | No per-app settings gear documented. "Desktop settings" are grouped in shortcut picker (settings dialogs), not per-app gear. | [verified] shortcuts doc mentions "Desktop settings" group; [unknown] no per-app gear. |
| App presets / quick launch inside app | No in-app "preset app cards" like our app's detected apps list were documented for 10.x in-app mode. Closest equivalents are Linux app shortcuts and terminal/desktop actions. | [inferred] absence in fetched docs; [unknown]. |

---

## 8. Distros, desktops, installation mechanics, storage, multi-distro

### 8.1 Distros/desktops (current Andronix 10.1 / 2.0 line)

Free distros listed on site (10.1): Ubuntu 26.04 LTS, Ubuntu 24.04 LTS, Debian 13, Kali Linux rolling, Fedora 44, Arch Linux rolling, Manjaro ARM stable, Alpine 3.24, Void rolling. [verified] https://andronix.app/

Desktops in in-app install flow: XFCE, LXQt, MATE, KDE Plasma (and command-line only). KDE available on selected distros (site says Debian/Ubuntu 26.04/Kali have KDE option in cards; docs say KDE Plasma option generally with RAM warning). [verified] site cards + install-in-app doc.

The newer `andronix` installer README (2.0 Termux installer) also lists same distro set and desktop support matrix (KDE on Debian, Ubuntu 26.04, Kali; 4GB RAM). [verified] https://raw.githubusercontent.com/AndronixApp/andronix/main/README.md

### 8.2 Installation mechanics

- In-app mode: downloads ready-made image, checks it, unpacks, sets up distro, installs desktop/browser with distro package manager, creates normal user. [verified] what-is-andronix.
- No root, no commands for in-app flow. [verified] site/install docs.
- Termux/2.0 installer mechanics (for context): one Go binary per CPU, bootstrap via `get.sh`, downloads rootfs tarballs from dl.andronix.app (Cloudflare R2) with sha256 checks, OCI registry fallback, resumable/checked downloads, Android/proot compatibility fixes. [verified] andronix README/DESIGN.

### 8.3 Storage layout

- In-app distros live in app's private storage; uninstalling Andronix deletes distros (backup first). [verified] standalone-vs-termux.
- Shared folders / Import / "Send to Linux" / Linux home in Files app available (Android files in Linux setting mentioned). [verified] settings doc (details on that specific page not fully fetched here, but referenced).
- Legacy Termux layout (AndronixOrigin/old): scripts used `~/andronix-fs` etc. (historical). [verified] AndronixOrigin README era patterns; [inferred] exact 8.x paths vary by script.

### 8.4 Shared storage

- Android files in Linux setting exists (shared folders, Import, Linux home in Files app). [verified] settings doc.
- On Android 11+ in-app mode, Linux can't see files other apps put in Download/Andronix; use Import or Send to Linux. [verified] troubleshooting-in-app.

### 8.5 Multi-distro

- Multiple distros can be installed/listed; one runs at a time. [verified] your-linux/install docs.
- Installing another desktop/edition of same distro can replace existing one (warning in troubleshooting). Different distros can coexist. [verified] troubleshooting-in-app.

### 8.6 Backup/restore

- No in-app backup yet (explicit). "Back up your files" doc referenced from nav; settings/limitations context indicates backup/restore for Termux and migration path exists. [verified] limitations/sound/settings nav; [inferred] "Back Up Your Files" page likely gives manual file copy guidance.
- Termux-side: `andronix backup <distro> --to storage` and `andronix restore` exist in 2.0 installer. [verified] andronix README.
- Migration from Termux to in-app: backup in Termux then choose backup in Andronix app to restore into app. [verified] standalone-vs-termux.

### 8.7 GPU/audio notes

- Audio: built-in output, no mic yet. [verified] sound/limitations.
- GPU: experimental VirGL-based acceleration, off by default, per-device results vary; can be slower than software on fast devices; zero-copy fullscreen optimization when full-screen OpenGL window. [verified] gpu doc.

---
## 9. Monetization and UX lessons

### 9.1 Monetization / paywalls

- Base app and all listed distros/desktops are free. [verified] andronix.app.
- Paid products: Modded OS editions, Modded Pass, Andronix Complete (Modded Pass + Premium). [verified] modded-os docs/site.
- Old README (AndronixOrigin master) mentions Andronix Premium with perks like "online sync with Andronix Commands and a web-app to access it from any device" and ad-free claim; also says "partially open-source" and paid modded files/app closed-source. [verified] https://raw.githubusercontent.com/AndronixApp/AndronixOrigin/master/README.md.
- Pricing is region/PPP-adjusted and Google Play shows final price. [verified] modded docs/site.

### 9.2 Ads / IAP UX

- Old README claims "completely Ad-free" (for Andronix overall). [verified] AndronixOrigin master README (historical claim).
- Current 10.1 pages fetched did not mention ads; monetization shown as Modded OS purchases. [verified] absence on fetched pages; [inferred] likely still no ads but not re-stated on fetched 10.1 pages.

### 9.3 Onboarding / trust / support UX

- Strong "no root, no commands" positioning and 3-step onboarding on website. [verified] andronix.app.
- "Stuck? Ask the Andronix assistant" on docs with screenshot support / sign-in note. [verified] docs home.
- In-app/flow troubleshooting uses clear reason + "What to try" + "Try again" + "Report a problem/Send report". [verified] install/troubleshooting docs.
- Auto problem reports opt-in (off until Always). [verified] settings.
- Self-check explains unsupported devices with concrete reasons. [verified] requirements.

### 9.4 Review/complaint signals (limited by environment)

Direct Play review scraping was not reliable through static fetch in this environment. [verified] Play page fetch did not expose review text.

Observed proxy signals:
- APKPure version notes mention crash fixes (empty paste in terminal, very long report text; invalid proxy setting crash; DeX/start-screen issue). [reported] APKPure download pages (https://apkpure.net/.../10.1.1, https://apkpure.com/.../10.1.9).
- Docs include extensive troubleshooting for black screen, signal 9, install stuck, old-kernel issues, and Android background kills. [verified] docs nav/troubleshooting pages. [inferred] these are likely common pain points.

What users likely love/hate (inferred, needs review scrape to confirm):
- Likely love: no-root/no-command setup, one-tap install, in-app desktop, sound/keyboard/mouse/tablet support, many distros. [inferred] from product positioning and features.
- Likely hate: Android 12+ process kills (signal 9), install/download failures, device compatibility limits, black screen on old kernels/GPU issues, one-distro-at-a-time limitation, no microphone/backup-in-app/SSH limitations. [inferred] from troubleshooting/limitations emphasis.

---

## 10. Open-source pieces and relationship

### 10.1 Repos

| Repo | Role | Status / facts | Evidence / label |
|---|---|---|---|
| `AndronixApp/AndronixOrigin` | Legacy open-source installer/scripts/backend for Termux-based flow; app 8.x scripts on master branch | Public, MIT license, 3063 stars / 559 forks (API snapshot 2026-12-08), default branch `main`, description explicitly mentions Termux+proot and app 8.x scripts on master branch. Created 2019-08-02. | [verified] GitHub API (https://api.github.com/repos/AndronixApp/AndronixOrigin) |
| `AndronixApp/andronix` | New Andronix 2.0 installer (Go) for Termux; behind app 10 / also standalone | Public, MIT license, 14 stars / 3 forks (API snapshot), Go language, created 2026-09-26, homepage docs.andronix.app. | [verified] GitHub API (https://api.github.com/repos/AndronixApp/andronix) |
| `AndronixApp` org | Hosts related repos (docs, .github, etc.) | Org page states "The power of Linux on your Android" and 2.2k followers. | [verified] https://github.com/AndronixApp |

### 10.2 What AndronixOrigin actually does

- Provides scripts/installers used with Termux + PRoot to install distros/desktops; old README says "Andronix uses PRoot..." and "use Termux as the terminal..." [verified] master README.
- Not the Android app source. It is "partially open-source" ecosystem context: old README says scripts/tar files available but actual Android app and modded OS files are closed-source. [verified] master README.
- Main-branch structure (current) includes `assets.go`, `cmd`, `compat`, `desktops`, `distros`, `ci`, `DESIGN.md` etc., indicating the repo evolved to host installer implementation/data (not just old shell scripts). [verified] GitHub contents API.
- DESIGN.md in AndronixOrigin/andronix describes a Go-based `andronix` CLI installer (Charm stack, rootfs download, proot command builder, VNC/desktop setup, etc.). [verified] DESIGN.md headers/content.

### 10.3 What is open vs closed (practical)

Open/reusable (verified): 
- 2.0 installer code/data in `AndronixApp/andronix` (MIT). [verified]
- Legacy installer scripts in AndronixOrigin (MIT). [verified]
- Open-source component source/build scripts for in-app runtime libs disclosed via releases (`proot`, `talloc`, `libandroid-shmem`, `virglrenderer` patch/build scripts). [verified] source-code docs.

Closed/proprietary:
- Actual Android app code/UI/business logic. [verified] old README statement; no app source repo found.
- `libandronix.so` and `libandronixpresent.so` are Andronix's own license. [verified] source-code docs.
- Modded OS images/assets/paywalled content delivery. [verified] modded docs/old README.

### 10.4 Licensing

- AndronixOrigin: MIT. [verified] GitHub API.
- andronix installer repo: MIT. [verified] GitHub API.
- In-app runtime components: GPL-2.0 (proot fork), LGPL-3.0-or-later (talloc), BSD-3-Clause (libandroid-shmem), MIT (virglrenderer/libepoxy), Andronix own license (libandronix/libandronixpresent). [verified] source-code docs.

---
## 11. What we should adopt (concrete, implementable lessons)

These are product/UX/architecture lessons compatible with our project constraints (Flet UI, native Termux:X11 display, no WebView, no reintroduced Termux dependency). Each item is an implementation direction, not a request to copy proprietary code.

| Area | Andronix behavior (verified/inferred) | What we should adopt in our app | Priority |
|---|---|---|---|
| Onboarding / trust | Clear "no root, no commands" value prop; 3-step flow; device self-check with reasoned fallback. [verified] | Keep onboarding explicit about what runs locally, required Android version/ABI, and why a feature is unavailable (specific reason string). Add a preflight check screen for storage/ABI/Android version before install. | High |
| Install UX | Stepwise progress, bytes/time-left, background install continues, notification with cancel/return, clear failure reason + Try again + Report problem. [verified] | Standardize install/session state machine with user-visible steps, ETA/bytes, persistent notification actions (Open/Cancel/Retry), and structured error categories (network/storage/permissions/device unsupported). | High |
| First-run to desktop | "Open desktop" CTA after install; loading phases "Starting Linux / Starting desktop / Almost ready". [verified] | Add explicit post-install CTA and staged startup progress for display sessions (runtime boot, X server, desktop/app launch) instead of generic spinner. | High |
| Session persistence | Back leaves desktop but Linux keeps running; reopen from notification/Home; warns/recovers from Android kills. [verified] | Keep X11 sessions alive across activity backgrounding; provide notification with Open/Stop/Mute and "session killed" recovery path with logs. | High |
| Single-session guardrails | One distro runs at a time; opening another prompts to stop current. [verified] | Enforce/communicate one-active-session constraints where needed (or per-display constraints) with clear stop/switch dialog; avoid silent failures. | Medium |
| Desktop size/scaling presets | Standard/Sharp/Native with sensible defaults by device class. [verified] | Add user-facing resolution presets (performance/balanced/sharp/native) and remember per distro/app; apply live when safe. | High |
| Input modes | Direct touch + touchpad mode, remembered; clear gesture mapping. [verified] | Expose touch mode toggle (direct/trackpad) with on-screen gesture help; persist per display profile. | High |
| Keyboard ergonomics | Extra key row, sticky/locked modifiers, hardware keyboard detection/shortcuts. [verified] | Improve extra-keys bar: sticky Ctrl/Alt/Shift, Esc/Tab/arrows, hide redundant on-screen keys when hardware keyboard attached; add shortcuts for fullscreen/toolbar. | High |
| Mouse capture UX | Fullscreen mouse capture with explicit release shortcut (Ctrl+Alt). [verified] | In native X11 activity, support pointer capture in fullscreen and visible release hint/shortcut. | Medium |
| Clipboard | Two-way clipboard sync with predictable timing. [verified] | Ensure Android<->X11 clipboard sync both directions; document when sync happens (focus change) if event-driven sync is limited. | High |
| Audio controls | Mute in toolbar and notification; sound continues in background. [verified] | Add mute/unmute surface in both in-session UI and notification; keep audio lifecycle tied to running display/session. | Medium |
| Home screen shortcuts | Pin Linux app/terminal to Android home with icon; launcher fallback via app icon shortcuts; graceful behavior when distro removed. [verified] | Implement pinned shortcuts for "Open distro shell" / "Open desktop" / "Open app command" using ShortcutManager; include fallback path and stale-shortcut handling message. | High |
| App discovery/icons | Shortcut picker lists distro apps with icons and search, groups desktop settings. [verified] | Build an "Apps" picker from `.desktop` entries in rootfs (name/icon/exec/categories), searchable; allow pinning and launching commands; group settings/tools separately. | High |
| Home management | "Your Linux" list shows running state/open/stop/menu actions. [verified] | Make Home a session-oriented control plane: running badge, Open/Stop, terminal, display actions, per-distro menu. | Medium |
| Safe mode / recovery | Safe mode and black-screen recovery; GPU auto-disable after black screen. [verified] | Add "safe display mode" (software rendering / conservative settings) and auto-fallback after failed startup/black screen with user-visible explanation. | High |
| Problem reporting | Structured report flow with prefilled context and optional logs. [verified] | Add "Report problem" action that bundles last install/session logs + device/app metadata with redaction preview. | Medium |
| Device adaptation | Tablet/foldable layouts, navigation rail/two-pane, tabletop mode. [verified] | Optimize for large screens/foldables: two-pane home/details on wide screens; preserve session on fold/rotate; consider tabletop control layout later. | Low/Medium |
| Migration/import | Move Termux distro into app via backup import. [verified] | Provide import path for existing proot-distro/rootfs tarballs/backups where safe; keep Termux-independent runtime. | Medium |

## 12. What we must not copy

| Do not copy | Why | Evidence / label |
|---|---|---|
| Proprietary Andronix presenter/runtime code (`libandronix.so`, `libandronixpresent.so`) or any decompiled behavior treated as implementation spec | Closed-source/proprietary; legal/reuse risk. | [verified] source-code docs list Andronix own license (https://docs.andronix.app/miscellaneous/source-code) |
| Closed Modded OS images/assets/paywall delivery mechanisms | Proprietary paid content/distribution. | [verified] modded-os docs/old README |
| Termux dependency for the core in-app experience | Regresses our architecture and contradicts Andronix 10.1 in-app direction and our product goal. | [verified] Andronix in-app mode needs no Termux (docs); project constraint from maintainer |
| WebView-based desktop rendering / fake terminal-display bridge | Conflicts with our native Termux:X11 display architecture and performance/input goals. | [verified] our architecture uses native Xlorie/MainActivity (local docs/architecture.md); [inferred] WebView would be inferior for this use case |
| Any "hacky" requirement for root / SELinux bypass / system modification | Against product promise and Android constraints. | [verified] Andronix and our app both position no-root |
| Copying Andronix branding, paid edition names/assets, or store copy | Trademark/content infringement risk. | [inferred] standard legal caution; Andronix branding is proprietary |
| Telemetry/reporting without consent/preview | Trust/regulatory risk; Andronix uses opt-in/notice patterns. | [verified] Andronix telemetry notice/opt-out in installer; auto problem reports off until chosen (settings/README) |

## 13. Known unknowns (and how to verify)

| Unknown | Best current hypothesis | How to verify later | Confidence |
|---|---|---|---|
| Exact Android package/versionCode lineage across 8.x -> 10.x (and whether any package ID changed historically) | Current Play package is `studio.com.techriz.andronix`; `com.andronix.app` is domain only. | Check Play Console listing history (owner), APKMirror/APKPure version metadata, and `adb shell pm list packages` / APK manifest from multiple historical APKs. | Medium |
| Actual in-app presenter implementation (X server? embedded viewer? custom compositor?) | Likely proprietary native presenter in `libandronixpresent.so` with Android Activity UI; still proot-based runtime. | APK static inspect (classes/strings/manifest), inspect native symbols/strings, observe runtime process/classes with `adb shell dumpsys activity` on device. | Low-Medium |
| Whether in-app mode uses VNC/RFB internally or direct surface rendering | Direct/native surface rendering is more plausible than VNC for local in-app mode; VNC is documented separately for remote use. | APK strings/resources for RFB/VNC libs; runtime network socket inspection; class names around presenter. | Medium |
| Exact Android components (activities/services/receivers/providers) | There are likely activities/services for desktop, terminal, install, notifications; but names unknown. | `aapt dump badging/xmltree` or `apkanalyzer manifest print`; decompiled manifest inspection in temp dir. | Low |
| Whether microphone permission/feature exists in manifest but unused | Docs say "no microphone yet"; manifest may still omit or include future plumbing. | APK manifest permission check. | Medium |
| Widget/pinned shortcut/deep link support at manifest level | User-facing docs confirm "add app to home screen"; no widgets/deep links documented. | Inspect manifest for `AppWidgetProvider`, `shortcut.xml`, intent filters/custom schemes. | Medium |
| Background execution mechanism | Likely foreground service + notification; exact type unknown. | Inspect manifest/service types and runtime `dumpsys activity services`. | Medium |
| Multi-window/split-screen/PiP support | Tabletop/foldable support exists; Android split-screen/PiP unknown. | Manifest `supportsPictureInPicture`/resizeableActivity and on-device testing. | Low |
| How app icons are extracted for shortcut picker | Likely `.desktop` file parsing inside distro filesystem/icons themes. | Observe filesystem reads in instrumented run or inspect app code behavior from APK strings; test by adding/removing desktop entries. | Medium |
| Backup format for in-app distros (if any hidden/internal) | Docs say no in-app backup yet; Termux has tar backup/restore. | Check app settings/storage dirs on device and APK strings for backup/export code paths. | Medium |
| Premium feature set (current 10.x) beyond bundle mention | Premium exists in bundle/pricing; exact perks unclear in fetched pages. | Check Play in-app products, billing SKU descriptions from APK, or account UI on device. | Low |
| Real user sentiment (love/hate) | Inferred pain points: signal 9/background kills, install failures, black screen/kernel/GPU, one-session limit. | Scrape Play reviews by version, Reddit r/AndronixApp, Discord issue themes, YouTube comments with date/version filters. | Low |

## 14. Practical comparison notes for our project (context)

| Topic | Andronix (real app) | Our app (this repo) | Takeaway |
|---|---|---|---|
| Core runtime | PRoot-based, no root. [verified] | PRoot-based, no root. [verified local README/architecture] | Same fundamental constraint; differentiation is UX + native display integration. |
| In-app desktop | Proprietary presenter in Andronix app (10.1 in-app mode). [verified/inferred] | Native Termux:X11 (Xlorie) activity in-app, no WebView/RFB. [verified local architecture] | We already have a strong native-display architecture; focus on UX parity. |
| Termux dependency | 10.1 in-app mode does not need Termux; Termux mode still supported. [verified] | No Termux dependency. [verified local README/architecture] | Keep this hard rule. |
| Multi-session | One distro at a time (app-level). [verified] | Multiple X11 displays/sessions supported per architecture; one session per `container:display`. [verified local architecture] | Our model is more flexible; UX must stay understandable. |
| Shortcuts | Can pin Linux app/terminal to home screen. [verified] | No equivalent documented in local README; opportunity. [inferred] | High-value parity feature. |
| GPU | Experimental VirGL, off by default, auto-disable on black screen. [verified] | No equivalent GPU acceleration feature documented locally. [unknown] | Consider only after stability; add safe fallback. |

## 15. Source log (primary/secondary)

Primary (verified first-party):
- https://andronix.app/
- https://docs.andronix.app/
- https://docs.andronix.app/start-here/what-is-andronix
- https://docs.andronix.app/start-here/requirements
- https://docs.andronix.app/install/in-the-app
- https://docs.andronix.app/install/standalone-and-termux
- https://docs.andronix.app/desktop/in-the-app
- https://docs.andronix.app/desktop/tablets
- https://docs.andronix.app/use/your-linux
- https://docs.andronix.app/use/shortcuts
- https://docs.andronix.app/use/sound
- https://docs.andronix.app/use/gpu
- https://docs.andronix.app/reference/settings
- https://docs.andronix.app/reference/limitations
- https://docs.andronix.app/troubleshooting/in-the-app
- https://docs.andronix.app/modded-os/modded-os
- https://docs.andronix.app/miscellaneous/source-code
- https://play.google.com/store/apps/details?id=studio.com.techriz.andronix (fetched; limited metadata extractable statically)
- https://github.com/AndronixApp/AndronixOrigin (API/raw README/DESIGN)
- https://github.com/AndronixApp/andronix (API/raw README/DESIGN)

Secondary (reported/limited):
- https://apkpure.net/andronix-linux-on-android/studio.com.techriz.andronix (version metadata snippet)
- https://apkpure.net/andronix-linux-on-android/studio.com.techriz.andronix/download
- https://apkpure.com/andronix-linux-on-android/studio.com.techriz.andronix/download/10.1.2
- https://apkpure.com/andronix-linux-on-android/studio.com.techriz.andronix/download/10.1.9

Local context (for comparison only):
- `/home/Nwokike/.zcode/workspace/default/proot-distro/README.md`
- `/home/Nwokike/.zcode/workspace/default/proot-distro/docs/architecture.md`

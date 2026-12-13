<a id="top"></a>

<div align="center">
  <img src="banner_play.png" alt="Proot Distro X11: run Linux on Android without root, X11 desktop and GUI apps" width="720" />

  <p>
    <b>Linux on Android, no root.</b><br/>
    Run Debian, Alpine, Fedora, Arch, Kali, openSUSE or any Docker image in a
    rootless container, with a real X11 desktop, a terminal and GUI apps.
    No root, no system modification, no Termux.
  </p>

  <p>
    <a href="https://play.google.com/store/apps/details?id=ng.kiri.prootdistro"><img src="https://img.shields.io/badge/Google_Play-Android-3DDC84?style=for-the-badge&logo=google-play&logoColor=white" alt="Install Linux on Android from Google Play" /></a>
    <a href="https://github.com/Nwokike/proot-distro/releases/latest"><img src="https://img.shields.io/badge/Download-APK-orange?style=for-the-badge&logo=android&logoColor=white" alt="Download the Linux on Android APK" /></a>
    <img src="https://img.shields.io/badge/Built_with-Flet_1.1.4-00B0FF?style=for-the-badge&logo=flutter&logoColor=white" alt="Built with Flet" />
    <img src="https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.14" />
  </p>

  <p>
    <a href="#download">Download</a> ·
    <a href="#the-app">The app</a> ·
    <a href="#linux-containers-on-android-no-root">Containers</a> ·
    <a href="#native-x11-desktop-on-android">Desktop</a> ·
    <a href="#desktop-apps-on-android">Desktop apps</a> ·
    <a href="#linux-terminal-on-android">Terminal</a> ·
    <a href="#file-manager-and-backups-on-android">Files</a> ·
    <a href="#display-options">Display options</a> ·
    <a href="#architecture">Architecture</a>
  </p>
</div>

---

## Download

| Platform | Download |
| :---: | :--- |
| **Google Play** | [Install from the Play Store](https://play.google.com/store/apps/details?id=ng.kiri.prootdistro) |
| **APK, ARM64** | [proot-distro-x11-arm64-v8a.apk](https://github.com/Nwokike/proot-distro/releases/latest/download/proot-distro-x11-arm64-v8a.apk) |
| **APK, x86_64** | [proot-distro-x11-x86_64.apk](https://github.com/Nwokike/proot-distro/releases/latest/download/proot-distro-x11-x86_64.apk) |

Android 8.0 and newer, ARM64 or x86_64.

---

## The app

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="screenshots/home_manual_display.png"><img src="screenshots/home_manual_display.png" width="100%" alt="Home with containers, Open desktop, Install desktop and Manual display"></a><br/>
      <sub>Home: containers, Open desktop, Install desktop and Manual display.</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="screenshots/native_desktop.png"><img src="screenshots/native_desktop.png" width="100%" alt="XFCE running as a native Android window with panel and applications menu"></a><br/>
      <sub>XFCE, its panel and menu, running as a native Android window.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="screenshots/desktop_install_chooser.png"><img src="screenshots/desktop_install_chooser.png" width="100%" alt="Choose XFCE or LXQt for a container"></a><br/>
      <sub>XFCE or LXQt, with this container's size and editable commands.</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="screenshots/apps_pin.png"><img src="screenshots/apps_pin.png" width="100%" alt="Pin a detected app to the Android home screen"></a><br/>
      <sub>Pin a detected app to the Android home screen.</sub>
    </td>
  </tr>
</table>

---

## Linux containers on Android, no root

Install any Docker image: Alpine, Debian, openSUSE Tumbleweed or Leap, Manjaro,
Kali, Fedora, Void (glibc or musl), Ubuntu, or any public
reference. Home lists those
tiles in that order, with Ubuntu last. Tapping a
container opens its desktop. With no desktop, the main action installs one,
the terminal icon opens a shell, and **Manual display** runs one app, command
or desktop. Custom names, architectures and insecure registries are supported.

2.1.0 adds real Linux users: choose the username at onboarding; every new
container creates it with sudo. Each container card has a user pill after its
name, so you can switch that container between its users and root, and
terminal, desktop and app launches follow it. A container can hold more than
one user: **New Linux user** asks for a username and an optional password, and
each user gets its own home and sudo rules. A password makes sudo ask for that
user's password, including openSUSE, which no longer asks for root's; a blank
password keeps passwordless sudo. Fedora ships `sudo` execute-only, which
PRoot's loader cannot read as a normal user, so provisioning restores the
standard readable setuid mode; without that, only root could run it. Void
receives the shadow/PAM account database its minimal image lacks, so setting a
password is verified instead of silently doing nothing. Root stays available,
and older containers get Create and Repair user actions.

Upgrading from 1.2.1 keeps containers and installed desktops in place. The old
Xvnc/noVNC viewer is gone, but the desktop packages are untouched and the same
desktop now starts in the native X11 window.

<table>
  <tr>
    <td width="50%" valign="middle">
      <p><b>Install desktop</b> offers <b>XFCE</b>
      and <b>LXQt</b>. Both install only the session,
      window manager, panel, dbus, icon, font and mime packages. Installing a second
      desktop is cheap because the shared packages are already there. The exact
      commands can be opened and edited before anything runs, and any other
      desktop can be registered with its start command after installing it in
      the terminal.</p>
    </td>
    <td width="44%" align="center" valign="middle">
      <a href="screenshots/desktop_install_chooser.png"><img src="screenshots/desktop_install_chooser.png" width="100%" alt="Choose XFCE or LXQt for a Linux container on Android"></a><br/>
      <sub>XFCE or LXQt, with this container's size and editable commands.</sub>
    </td>
  </tr>
</table>

Where the package manager has a reliable dry-run (`apt`, `dnf`, `zypper`,
`xbps`), the chooser shows this container's download and installed size. Arch,
Manjaro and Alpine show the estimate because `pacman` takes the database lock
and `apk` has no reliable delta.

Ubuntu uses **Epiphany** as its browser: Ubuntu's Firefox and Chromium packages
are snap transitions that cannot run under proot. Other distributions keep
Firefox, and the browser is set as the desktop default.

---

## Native X11 desktop on Android

Termux:X11's X server (Xlorie) runs inside the app, and the desktop opens as a
**real Android Activity**, rendered straight to the display with EGL. There is
no WebView, no browser viewer and no RFB. You get native touch and trackpad
gestures, the soft keyboard with autocorrect, clipboard in both directions,
extra keys, Picture-in-Picture and multiple displays, each with its own window.
PulseAudio runs in the app too, so a container needs nothing installed for
sound.

<table>
  <tr>
    <td width="60%" align="center" valign="middle">
      <a href="screenshots/manual_display_app.png"><img src="screenshots/manual_display_app.png" width="100%" alt="Manual display running a desktop app over the Display tab"></a><br/>
      <sub>Manual display: one app or command with its own screen options.</sub>
    </td>
    <td width="56%" valign="middle">
      <p>One finger drags the mouse, two fingers scroll, pinch zooms. The native
      window's own toolbar opens the keyboard and extra keys. Every Termux:X11
      option is in Settings, applied live and kept after closing the page.</p>
    </td>
  </tr>
</table>

Closing the window, or the whole app, only detaches it: the desktop, its apps
and audio keep running. The persistent notification or the Running row reopens
the same window. Stop or Exit is the only teardown.

---

## Desktop apps on Android

Full desktop applications run for real. Electron apps need `--no-sandbox`
under proot. The app exports the compatibility environment to every display
and shell, so it is the primary path for Electron, Chromium, Firefox, WebKit
and QtWebEngine; a per-app **no sandbox** switch remains as a backup. No
per-app flags are required in the normal case.

### VS Code, Chromium, Electron

Editors, browsers and Electron apps open in the same native window as a
desktop. VS Code keeps its Marketplace, extensions and Copilot. QtWebEngine
apps such as Falkon and qutebrowser get their own documented sandbox opt-out,
and Chromium and Firefox start from the same environment.

<div align="center">
  <a href="screenshots/vscode_marketplace.png"><img src="screenshots/vscode_marketplace.png" width="100%" alt="VS Code with Marketplace and Copilot on Android"></a><br/>
  <sub>VS Code with its Marketplace and Copilot running natively on Android.</sub>
</div>

---

## Run any Linux GUI app on Android

Any X11 command runs on its own display. Apps installed inside a container are
detected from their `.desktop` entries as one-tap presets, with their real
icons. Search and filter the list, save your own commands with their work dir
and env, or pin an app to the Android home screen.

<table>
  <tr>
    <td width="44%" align="center" valign="middle">
      <a href="screenshots/apps_pin.png"><img src="screenshots/apps_pin.png" width="100%" alt="Pin a detected Linux app to the Android home screen"></a><br/>
      <sub>Pin a detected app to the Android home screen.</sub>
    </td>
    <td width="56%" valign="middle">
      <h3>Detect, run, pin</h3>
      <p>A detected app runs on its own display with one tap, or starts from a
      pinned shortcut with its real icon. A preset without an icon uses the app
      icon, and a removed container is reported instead of crashing.</p>
    </td>
  </tr>
</table>

**Manual display** runs one app, command or desktop with its own working
directory, environment, binds and screen options. Fullscreen,
Picture-in-Picture, microphone and the no-sandbox backup are switches on that
launch, not global guesses.

---

## Linux terminal on Android

A real PTY, not a command runner: container tabs, sticky <kbd>CTRL</kbd> and
<kbd>ALT</kbd>, extra keys, search, zoom and four themes. The default theme
follows the app mode: Dracula in dark and Colab Light in light.

<table>
  <tr>
    <td width="50%" align="center" valign="top">
      <a href="screenshots/terminal_alpine_light.png"><img src="screenshots/terminal_alpine_light.png" width="100%" alt="Alpine Linux terminal on Android"></a><br/>
      <sub>Alpine shell installing OpenCode.</sub>
    </td>
    <td width="50%" align="center" valign="top">
      <a href="screenshots/terminal_opencode_light.png"><img src="screenshots/terminal_opencode_light.png" width="100%" alt="Running OpenCode in the Linux terminal on Android"></a><br/>
      <sub>Running OpenCode in the same shell.</sub>
    </td>
  </tr>
</table>

---

## File manager and backups on Android

Browse the container filesystem, preview text, images and binary files (type
and size, no garbage), run a file in place with its output streamed, or start
it in a display or a terminal from the file's own folder. Upload, download,
zip, copy and sync with checksum verification, and back up or restore a
container in any tar format.

<table>
  <tr>
    <td width="54%" valign="middle">
      <h3>Preview, run, move</h3>
      <p>Tap a file to preview it. Text files open in a monospace view, images
      inline, and binaries as a type and size card. Run, Display and Terminal
      start it with the file's folder as the working directory.</p>
    </td>
    <td width="46%" align="center" valign="middle">
      <a href="screenshots/files.png"><img src="screenshots/files.png" width="100%" alt="Browse a Linux container's files on Android"></a><br/>
      <sub>Browse, filter and act on files in place.</sub>
    </td>
  </tr>
</table>

Backups never go through memory: the archive is staged, then saved to a folder
you pick or handed to the system share sheet.

---

## Display options

<table>
  <tr>
    <td width="44%" align="center" valign="middle">
      <a href="screenshots/settings.png"><img src="screenshots/settings.png" width="100%" alt="Display defaults: resolution, filtering, PiP and keyboard"></a><br/>
      <sub>Display defaults in Settings.</sub>
    </td>
    <td width="56%" valign="middle">
      <h3>Live defaults, per-launch overrides</h3>
      <p>Settings holds every Termux:X11, audio and login option so every new
      display starts with your choices, with changes applied live and kept
      after closing the page. The Manual display sheet exposes the screen
      options again for that launch, and the Display tab keeps each session's
      log with a Copy button so a failure can be reported.</p>
    </td>
  </tr>
</table>

| Category | Options |
| :--- | :--- |
| **Desktop** | Install XFCE (recommended) or LXQt (lighter); after that Open starts it. Any other desktop can be registered with its start command. |
| **Display** | Display number, defaults to the next free one. |
| **Rendering and input** | Every Termux:X11 option: resolution modes, scale, exact or custom size, filtering, stretch, PiP, fullscreen, orientation, cutout, idle timeout, touch mode, pointer capture, stylus, keyboard, extra keys, user actions and clipboard. |
| **Audio** | Playback and mic, AAudio mode, latency, rates, format, channels, resampler and guest notifications. |
| **Login** | User, work dir, env, binds, shared tmp and home, isolation, low ports, hostname, kernel and emulator. |

**Microphone and audio.** Audio out and the microphone both run inside the app
through PulseAudio, so guest apps play sound with nothing installed. The
microphone is **on by default when a display starts**: the app asks for the
Android recording permission before the display starts, then loads the mic
source so guest apps see it from the beginning. The persistent notification's
Microphone action or the Running row's microphone item turns it off and on
again; turning it on always asks for the grant first. Playback is unaffected
by the mic state. AAudio performance mode, latency, speaker rate, mic rate,
mic format, mic channels and the PulseAudio resampler are all in Settings,
under Display defaults, and in the Manual display sheet.

---

## Also built in

- **Multiple displays at once**: sessions are keyed `container:display` and each opens its own native window, so several apps and several containers run side by side.
- **Cross-architecture images**: aarch64, arm, i686, x86_64 and riscv64, with QEMU user-mode bundled in the APK.
- **Background running**: a foreground service keeps shells, displays and installs alive while you use other apps, with an Exit action.
- **Shell with options**: every `pd login` flag, from users read out of the container's `/etc/passwd` to work dir, env, binds, shared tmp and home, isolation and low ports.
- **Start X display in your shell**: one tap starts a bare X server and exports `DISPLAY` into that shell, so `firefox` typed there opens in the native window; `--shared-tmp` shells are handled.
- **Docker Hub search and OCI installs**: search with a result limit, or type a full reference; choose an architecture, a custom name or an insecure registry.
- **Storage and cache**: containers and the OCI cache are measured separately, with sweep, build cache and app cache actions.
- **Build and push**: build a Dockerfile into an OCI image and push it to a registry from Settings, Developer tools.
- **Guest notifications**: apps inside the display can raise their notifications as native Android ones, best effort.
- **Bundled fonts**: core X fonts plus DejaVu TrueType, exposed to the guest, so Firefox and Electron apps render text without installing anything.
- **Report a problem**: copy the app log or a display log from the app and open GitHub Issues in one tap.

## Limits

- **X11 only.** Xlorie is an X11 server, so Wayland-only apps cannot render.
- **Emulated containers are slower.** Prefer a container matching the phone's architecture.

---

## Building

```bash
uv sync
uv run flet run
```

Android builds run in GitHub Actions. See [docs/release.md](docs/release.md) for
the release process, [docs/architecture.md](docs/architecture.md) for the
architecture and [docs/testing.md](docs/testing.md) for the device test matrix.

## Architecture

| Layer | Technology |
| :--- | :--- |
| UI | Flet 1.1.4 |
| Containers | `proot-distro` (proot based, no root) |
| Sessions | In-app PTY service |
| Display | Termux:X11 (Xlorie), PulseAudio, flet-x11 |
| Emulation | QEMU user-mode |
| Storage | App-private files |

Xlorie and PulseAudio run inside the app, so a container needs nothing
installed for a display. Xlorie listens on a Unix socket in the guest's `/tmp`;
PulseAudio reaches the guest on loopback.

## Privacy

No accounts, no telemetry. Container data stays in app-private storage. The X
server listens on a Unix socket inside that storage, so nothing is exposed to
the network. `proot` is userspace only: no root, no system modification.

---

## License

PRoot (GPL-2.0-or-later), proot-distro (GPL-3.0-only), talloc (GPL-3.0-or-later),
Termux:X11/Xlorie (GPL-3.0), PulseAudio (GPL-2.0-or-later), QEMU (GPL-2.0) and
Flet (Apache-2.0). Corresponding source, including the vendored Termux:X11 tree
and its adaptation patch, is in this repository and the flet-x11 repository.
Full license texts ship in `LICENSES/` and in Settings, About, Open-source
licenses.

Proot Distro X11 is an independent, unofficial client. It is not affiliated
with the Termux project, the proot-distro project, or any Linux distribution.
Linux is a trademark of Linus Torvalds.

<p align="right"><a href="#top">Back to top ↑</a></p>

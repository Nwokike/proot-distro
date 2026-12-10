<a id="top"></a>

<div align="center">
  <img src="banner_play.png" alt="Proot Distro X11: run Linux on Android without root, X11 desktop and GUI apps" width="720" />

  <p>
    <b>Linux on Android, no root.</b><br/>
    Real Debian, Ubuntu, Alpine, Fedora, Arch, Kali, openSUSE, or any public containers,
    a real X11 desktop, for GUI apps.
  </p>

  <p>
    <a href="https://play.google.com/store/apps/details?id=ng.kiri.prootdistro"><img src="https://img.shields.io/badge/Google_Play-Android-3DDC84?style=for-the-badge&logo=google-play&logoColor=white" alt="Install Linux on Android from Google Play" /></a>
    <a href="https://github.com/Nwokike/proot-distro/releases/latest"><img src="https://img.shields.io/badge/Download-APK-orange?style=for-the-badge&logo=android&logoColor=white" alt="Download the Linux on Android APK" /></a>
    <img src="https://img.shields.io/badge/Built_with-Flet_1.1.4-00B0FF?style=for-the-badge&logo=flutter&logoColor=white" alt="Flet" />
    <img src="https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  </p>

  <p>
    <a href="#download">Download</a> •
    <a href="#the-app">Screenshots</a> •
    <a href="#desktop-apps-on-android-vs-code-antigravity-chromium">Desktop Apps</a> •
    <a href="#display-options">Display Options</a> •
    <a href="#architecture">Architecture</a> •
    <a href="#building">Building</a>
  </p>
</div>

---

## Download

| Platform | Download |
| :---: | :--- |
| 🤖 **Google Play** | [Install from the Play Store](https://play.google.com/store/apps/details?id=ng.kiri.prootdistro) |
| 📦 **APK, ARM64** | [proot-distro-x11-arm64-v8a.apk](https://github.com/Nwokike/proot-distro/releases/latest/download/proot-distro-x11-arm64-v8a.apk) |
| 💻 **APK, x86_64** | [proot-distro-x11-x86_64.apk](https://github.com/Nwokike/proot-distro/releases/latest/download/proot-distro-x11-x86_64.apk) |

Android 8.0 and newer, ARM64 or x86_64.

---

## The app

<table>
  <tr>
    <td width="50%"><a href="screenshots/home_light.png"><img src="screenshots/home_light.png" width="100%" alt="Install Linux distros on Android without root"></a></td>
    <td width="50%"><a href="screenshots/home_dark.png"><img src="screenshots/home_dark.png" width="100%" alt="Linux on Android dark theme with a running X11 display"></a></td>
  </tr>
  <tr>
    <td width="50%"><a href="screenshots/install_confirm_light.png"><img src="screenshots/install_confirm_light.png" width="100%" alt="Install a Linux Docker image on Android"></a></td>
    <td width="50%"><a href="screenshots/install_progress_light.png"><img src="screenshots/install_progress_light.png" width="100%" alt="Linux container install log on Android"></a></td>
  </tr>
  <tr>
    <td width="50%"><a href="screenshots/search_results_light.png"><img src="screenshots/search_results_light.png" width="100%" alt="Search Docker Hub images on Android"></a></td>
    <td width="50%"><a href="screenshots/display_tab_light.png"><img src="screenshots/display_tab_light.png" width="100%" alt="Run Linux GUI apps on Android from the Display tab"></a></td>
  </tr>
  <tr>
    <td width="50%"><a href="screenshots/presets_light.png"><img src="screenshots/presets_light.png" width="100%" alt="Linux app presets on Android"></a></td>
    <td width="50%"><a href="screenshots/settings_light.png"><img src="screenshots/settings_light.png" width="100%" alt="Linux display, audio and terminal settings on Android"></a></td>
  </tr>
</table>

## Linux containers on Android, no root and no Termux

Install any Docker image: Debian, Ubuntu, Alpine, Fedora, Arch Linux, Manjaro,
Kali, openSUSE Tumbleweed or Leap, or any public reference. Tapping a container opens its desktop; with no desktop,
the main action installs XFCE or LXQt, the terminal icon opens a shell, and App
window runs one app or command. No root, no system modification, no separate
terminal app. Full
references, custom container names, target architectures and insecure registries
are all supported.

## Run any Linux GUI app on Android

Any X11 command runs on its own display. Apps installed inside a container are
detected automatically as one-tap presets, with an app-wide proot compatibility environment so Electron, Chromium and Firefox start without per-app flags. Save your own commands with their work dir and env.

<table>
  <tr>
    <td width="50%" align="center">
      <a href="screenshots/opencode_browser_wide.png"><img src="screenshots/opencode_browser_wide.png" width="100%" alt="OpenCode AI coding agent running on Android next to a browser"></a><br/>
      <sub>OpenCode answering a question about the browser tab open next to it</sub>
    </td>
    <td width="50%" align="center">
      <a href="screenshots/zcode_app.png"><img src="screenshots/zcode_app.png" width="100%" alt="ZCode IDE running on Android inside an X11 display"></a><br/>
      <sub>ZCode running inside the viewer</sub>
    </td>
  </tr>
</table>

## Desktop apps on Android: VS Code, Antigravity, Chromium

Full desktop applications run for real.
Electron apps need `--no-sandbox` under proot; the app exports the compatibility
environment to every display and shell, so no per-app checkbox is needed.

<table>
  <tr>
    <td width="50%" align="center">
      <a href="screenshots/vscode_marketplace.png"><img src="screenshots/vscode_marketplace.png" width="100%" alt="VS Code on Android with the Marketplace and Copilot"></a><br/>
      <sub>VS Code with Marketplace and Copilot</sub>
    </td>
    <td width="50%" align="center">
      <a href="screenshots/antigravity_ide_landscape.png"><img src="screenshots/antigravity_ide_landscape.png" width="100%" alt="Google Antigravity IDE running on Android in landscape"></a><br/>
      <sub>Google Antigravity IDE, full IDE in landscape</sub>
    </td>
  </tr>
</table>

<table>
  <tr>
    <td align="center">
      <a href="screenshots/desktop_session.png"><img src="screenshots/desktop_session.png" width="680" alt="Full Linux X11 desktop with a panel and file manager on Android"></a>
    </td>
  </tr>
  <tr>
    <td>
      <b>A desktop only when you want one.</b><br/><br/>
      The default path is desktop-first: tapping a container opens its desktop. With no desktop, <b>Install desktop</b> offers XFCE and LXQt. XFCE is recommended for every phone (it is the more complete, familiar desktop and works smoothly on 4 GB); LXQt stays as the lighter option. Alpine is the exception and offers LXQt only, because Alpine's current gdk-pixbuf cannot decode PNG under proot and XFCE's panel aborts; LXQt is unaffected. It installs only the session, window manager, panel, dbus, icon, font and mime packages. Once installed, Open starts that desktop and <b>App window</b> stays beside it. Any other desktop can be added with its start command after installing it in the terminal. This is LXQt with its panel, a file manager and desktop settings.
    </td>
  </tr>
</table>

## Linux terminal on Android

A real PTY, not a command runner: sticky <kbd>CTRL</kbd> and <kbd>ALT</kbd>, extra keys, search, zoom,
and four themes. The default theme follows the app mode, Dracula in dark and
Colab Light in light.

<table>
  <tr>
    <td width="50%" align="center">
      <a href="screenshots/terminal_alpine_light.png"><img src="screenshots/terminal_alpine_light.png" width="100%" alt="Alpine Linux terminal on Android"></a><br/>
      <sub>Alpine shell installing OpenCode</sub>
    </td>
    <td width="50%" align="center">
      <a href="screenshots/terminal_opencode_light.png"><img src="screenshots/terminal_opencode_light.png" width="100%" alt="Installing OpenCode in a Linux terminal on Android"></a><br/>
      <sub>Running OpenCode in the same shell</sub>
    </td>
  </tr>
</table>

## X11 desktop — a native Android window

Termux:X11's X server (Xlorie) runs inside the app and the desktop opens as a
**real Android Activity**, rendered straight to the display with EGL. No WebView,
no browser viewer, no RFB: native touch/trackpad gestures, the soft keyboard with
autocorrect, clipboard both ways, extra keys, PiP and multiple displays, each
with its own window. PulseAudio runs in the app too, so a container needs nothing
installed for sound either. Closing the window — or the whole app — leaves the
session running; tapping the persistent notification reopens it where it was.

<table>
  <tr>
    <td align="center">
      <a href="screenshots/desktop_session.png"><img src="screenshots/desktop_session.png" width="360" alt="A full Linux X11 desktop running natively on Android"></a>
    </td>
  </tr>
  <tr>
    <td>
      <b>Real gestures, real keyboard.</b><br/><br/>
      One finger drags the mouse, two fingers scroll, pinch zooms. The native window's own toolbar opens the keyboard and extra keys; Settings exposes every Termux:X11 option — resolution, scaling, orientation, input, keyboard, extra keys, user actions and clipboard — with changes applied live and kept after closing the page. The App window sheet repeats the screen options for that launch. The Display tab keeps each session's log with a Copy button so a failure can be reported.
    </td>
  </tr>
</table>

## Microphone and audio on Android

Audio out and the microphone both run inside the app through PulseAudio, so guest
apps play sound with nothing installed. The microphone is **on when a display
starts**: the app asks for the Android recording permission before the display
starts, then loads the mic source so guest apps see it from the beginning. The
persistent notification's **Microphone** action or the Running row's microphone
item turns it off and on again; turning it on always asks for the grant first.
Playback is unaffected by the mic state.

The audio surface is real: AAudio performance mode, latency, speaker rate, mic
rate, mic format, mic channels and the PulseAudio resampler are all in
Settings → Display defaults and in the App window sheet.

<table>
  <tr>
    <td align="center">
      <a href="screenshots/mic_voice_chat.png"><img src="screenshots/mic_voice_chat.png" width="360" alt="Microphone enabled, voice chat with Antigravity on Android"></a>
    </td>
  </tr>
  <tr>
    <td>
      <b>Microphone ready at launch.</b><br/><br/>
      The source is loaded before the guest app starts, so recording apps detect it immediately. The persistent notification's Microphone action turns it off or back on without leaving the native window. This is a voice chat with Antigravity, with the mic on.
    </td>
  </tr>
</table>

## File manager and backups on Android

Browse the container filesystem, preview text, images and binary files (type and
size, no garbage), run a file in place with its output streamed, or start it in a
display or a terminal (all from the file's own folder), upload, download, zip,
copy and sync with checksum verification. Back up and restore a container in any
tar format.

<table>
  <tr>
    <td align="center">
      <a href="screenshots/files_browser_light.png"><img src="screenshots/files_browser_light.png" width="360" alt="Linux container file browser on Android"></a>
    </td>
  </tr>
  <tr>
    <td>
      <b>Preview, run, move.</b><br/><br/>
      Tap a file to preview it. Text files open in a monospace view, images inline, binaries as a type and size card. Run, Display and Terminal start it with the file's folder as the working directory.
    </td>
  </tr>
</table>

---

## Also built in

- **Home shortcut for any app**: pin a detected app or a saved preset to the Android home screen with its real `.desktop` icon; tapping it starts that app on a display and falls back cleanly if the container was removed.
- **Multiple displays at once**: sessions are keyed `container:display` and each opens its own native window, so several apps and several containers run side by side.
- **Cross-architecture images**: aarch64, arm, i686, x86_64 and riscv64, with QEMU user-mode bundled in the APK.
- **Background running**: a foreground service keeps shells and displays alive while you use other apps, with an Exit action.
- **Shell with options**: every `pd login` flag, from users read out of the container's `/etc/passwd` to work dir, env, binds, shared tmp/home, isolation and low ports.
- **Start X display in your shell**: one tap starts a bare X server and exports `DISPLAY` into that shell, so `firefox` typed there opens in the native window; `--shared-tmp` shells are handled.
- **Docker Hub search and OCI installs**: search with a result limit, or type a full reference; choose an architecture, a custom name or an insecure registry.
- **Storage and cache**: containers and the OCI cache are measured separately, with sweep, build cache and app cache actions.
- **Build and push**: build a Dockerfile into an OCI image and push it to a registry from Settings, Developer tools.
- **Guest notifications**: apps inside the display can raise their notifications as native Android ones, best effort.
- **Bundled fonts**: core X fonts plus DejaVu TrueType, exposed to the guest, so Firefox and Electron apps render text without installing anything.
- **Report a problem**: copy the app log or a display log from the app and open GitHub Issues in one tap.
- **Updated proot-distro**: the container engine is pinned to the latest 5.11 release.

## Display options

| Area | Options |
| :--- | :--- |
| **Desktop** | Install XFCE (recommended) or LXQt (lighter); after that Open starts it. Any other desktop can be registered with its start command |
| **Display** | Display number, defaults to the next free one |
| **Rendering/input** | Every Termux:X11 option — resolution modes, scale, exact/custom size, filtering, stretch, PiP, fullscreen, orientation, cutout, idle timeout, touch mode, pointer capture, stylus, keyboard, extra keys, user actions, clipboard |
| **Audio** | Playback and mic, AAudio mode, latency, rates, format, channels, resampler, guest notifications |
| **Login** | User, work dir, env, binds, shared tmp/home, isolated, low ports, hostname, kernel, emulator |

The display, audio and login options live in Settings so every new display
starts with your choices; the App window sheet exposes the screen
options again for that launch. Every choice is stored and applies to a running
display immediately.

---

## Limits

- **X11 only.** Xlorie is an X11 server, so Wayland-only apps cannot render.
- **Emulated containers are slower.** Prefer a container matching the phone's architecture.

---

## Architecture

| Layer | Technology |
| :--- | :--- |
| UI | Flet 1.1.4 |
| Containers | `proot-distro` (proot based, no root) |
| Sessions | In-app PTY service |
| Display | Termux:X11 (Xlorie), PulseAudio, flet-x11 |
| Emulation | QEMU user-mode |
| Storage | App-private files |

Xlorie and PulseAudio run **inside the app**, so a container needs nothing installed for a display. The guest reaches them over shared loopback.

---

## Privacy

No accounts, no telemetry. Container data stays in app-private storage. The X server listens on a Unix socket inside that storage — nothing is exposed to the network. `proot` is userspace only: no root, no system modification.

---

## Building

```bash
uv sync
uv run flet run
```

Android builds run in GitHub Actions. See [docs/release.md](docs/release.md) and [docs/architecture.md](docs/architecture.md).

---

## License

PRoot (GPL-2.0-or-later), proot-distro (GPL-3.0-only), talloc (GPL-3.0-or-later), Termux:X11/Xlorie (GPL-3.0), PulseAudio (GPL-2.0-or-later), QEMU (GPL-2.0) and Flet (Apache-2.0). Corresponding source — including the vendored Termux:X11 tree and its adaptation patch — is available in this repository and in the flet-x11 repository. Full license texts ship in `LICENSES/` and in **Settings → About → Open-source licenses**.

Proot Distro X11 is an independent, unofficial client. It is not affiliated with the Termux project, the proot-distro project, or any Linux distribution. Linux is a trademark of Linus Torvalds.

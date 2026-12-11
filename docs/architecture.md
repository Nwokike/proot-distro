# Architecture (2.0.0)

The app is a rootless Linux container host for Android, built with Flet 1.1
(Python 3.14) and `proot-distro`.

```
Android app process
├─ Flet UI + controllers            src/screens, src/controller_actions
├─ proot-distro (host Python)       src/services/proot_service (sole importer)
├─ PTY sessions                     src/services/session_service + session_manager
├─ X server child                  /system/bin/app_process com.termux.x11.CmdEntryPoint
│                                   (libXlorie.so from the flet-x11 AAR)
└─ native display Activity          com.termux.x11.MainActivity, private :x11 process
   └─ LorieView (EGL → Surface)    Termux:X11 UI + its own Preferences screen
```

Key decisions:

- **Xlorie runs in the app**, not in the guest. A container needs no X packages for
  any command. Home is desktop-first: tapping a container opens its desktop; with
  no desktop the main action installs XFCE (recommended for every phone) or
  LXQt (the lighter option), and an app, command or desktop stays available as
  Manual display. Any other
  desktop is added from the terminal by saving its start command, which makes the
  card treat it as installed.
- **The display is a native Android Activity** (Termux:X11's own UI, shipped by
  the `flet-x11` extension AAR): EGL rendering into a Surface, IME, clipboard,
  touch/trackpad modes, PiP — no WebView, no RFB, no WebSocket, no encode/decode.
- **The guest connects over a Unix socket**: `DISPLAY=:N` and the X socket lives
  in the directory the guest sees as `/tmp` (the rootfs `/tmp`, or the app-wide
  shared dir when `--shared-tmp` is on). No xauth: the socket is app-private and
  access is local-UID based. `PULSE_SERVER=127.0.0.1:4713` stays as before, and
  every new shell opened while a display runs inherits the whole environment.
- **One session per `container:display`**, several displays per container are
  allowed, each in its own tagged Activity window. The server broadcasts its
  binder to the Activity. Closing the native window only detaches it: the
  onDestroy marker is consumed when the window is reopened, and the X server,
  guest apps and audio keep running. Only the Running-row Stop or the
  notification's Exit stops the session.
- **The microphone is on when a display starts.** The app obtains the Android
  grant before PulseAudio loads the source, so guest apps enumerate it at
  startup; the notification and the Running row can turn it off.
- **Guest notifications ride the session bus**: the display script starts
  `dbus-monitor` for `org.freedesktop.Notifications`, the app tails the log and
  forwards each `Notify` as a native Android notification (best effort).
- **X11 only.** Xlorie is an X11 server: Wayland-only apps cannot render. This is
  stated in onboarding and Help rather than implied.
- **`app_process` + hidden APIs** on the current target SDK is the one
  device-only risk; if Android blocks it, the fallback is a small `:x11`
  foreground Service that starts the server in-process.

## Native payloads

Three payload wheels built by `scripts/` from pinned Termux debs, declared
by name in `[tool.flet.android].dependencies` and built into `wheels/` by CI
(plus the flet-x11 extension wheel, built in its own repository):

| Wheel | Contents | Doc |
|---|---|---|
| `flet-proot` | proot + talloc + libandroid-shmem | [native-payloads/proot.md](native-payloads/proot.md) |
| `flet-pulseaudio` | PulseAudio + Android audio modules + closure | [native-payloads/pulseaudio.md](native-payloads/pulseaudio.md) |
| `flet-qemu` | QEMU user-mode emulators (4 non-host arches) + full shared-lib closure | [native-payloads/qemu.md](native-payloads/qemu.md) |

The X server ships in the **flet-x11 extension**
(github.com/Nwokike/flet-x11): a prebuilt `lorie.aar` with Termux:X11's Java
UI, resources, AIDL and `libXlorie.so` (arm64-v8a/x86_64), built from a
sha-pinned upstream commit and APK, plus the xkb/font data the server needs.

## Packaging rules

- Android only allows `execve` from the APK's native-library dir (W^X): every
  executable payload ships as `lib*.so` and is reached through a symlink.
- AGP only packages `lib*.so` names, so versioned sonames are rewritten in place
  at build time (same-or-shorter, NUL-padded).
- `split_per_abi = true`, `legacy_packaging = true` (extracts the .so files so
  `app_process` can load `libXlorie.so` by path).
- The APK payload budget is enforced in CI (64 MiB arm64).

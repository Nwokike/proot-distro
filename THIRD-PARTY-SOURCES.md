# Third-Party Sources — proot-distro v1.3.0 (Build 6)

This application incorporates third-party software components licensed under free and
open-source software licenses, including the GNU General Public License (GPL).

## Source Code Written Offer (GPL-2.0 §3(b) / GPL-3.0 §6(b))

The complete machine-readable Corresponding Source for the GPL-licensed components
(PRoot, Termux:X11's Xlorie, PulseAudio, QEMU, talloc and friends) and for this application
is available at:
https://github.com/Nwokike/proot-distro/tree/v1.3.0/
and via GitHub Releases at: https://github.com/Nwokike/proot-distro/releases/latest

This offer is valid for at least three (3) years from the date of release to any third
party for no charge other than the cost of physically performing source distribution.
To request source code via durable physical medium, contact: contact@nwokike.ng

## Native Payloads (Packaged in flet-proot)

The proot binaries are repackaged verbatim from the Termux repository with 16 KiB
PT_LOAD segment alignment, verified at build time:

| Package | Version | License | Upstream Source | Termux Pool URL | SHA-256 |
|---|---|---|---|---|---|
| `proot` (aarch64) | 5.1.107.104 | GPL-2.0-or-later | [proot](https://github.com/termux/proot) | [proot_5.1.107.104_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/p/proot/proot_5.1.107.104_aarch64.deb) | `deecd14c8f2e05f2235d9edddc211ba288033091e10dbc06c0619a5af6f064db` |
| `proot` (x86_64) | 5.1.107.104 | GPL-2.0-or-later | [proot](https://github.com/termux/proot) | [proot_5.1.107.104_x86_64.deb](https://packages.termux.dev/apt/termux-main/pool/main/p/proot/proot_5.1.107.104_x86_64.deb) | `4d921259207f8eb12e454771de21591427233a8a06cdd1352a33673d658d0eef` |
| `libtalloc` (aarch64) | 2.5.0 | GPL-3.0-or-later | [libtalloc](https://talloc.samba.org) | [libtalloc_2.5.0_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libt/libtalloc/libtalloc_2.5.0_aarch64.deb) | `556591f43bb773ad8777e1a29522640866a55f95dab71914418b94a8c58ad5a7` |
| `libtalloc` (x86_64) | 2.5.0 | GPL-3.0-or-later | [libtalloc](https://talloc.samba.org) | [libtalloc_2.5.0_x86_64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libt/libtalloc/libtalloc_2.5.0_x86_64.deb) | `b8c6d95f20075dc1f9ec6573575b2444e8d526e48e0d8d6d5cf4e071e6e06530` |
| `libandroid-shmem` (aarch64) | 0.7 | BSD-3-Clause | [libandroid-shmem](https://github.com/termux/libandroid-shmem) | [libandroid-shmem_0.7_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/liba/libandroid-shmem/libandroid-shmem_0.7_aarch64.deb) | `0da3a24d558b93c92bcf8d611e0826a99ff96e396b148e6cdf33b47c47c57ff6` |
| `libandroid-shmem` (x86_64) | 0.7 | BSD-3-Clause | [libandroid-shmem](https://github.com/termux/libandroid-shmem) | [libandroid-shmem_0.7_x86_64.deb](https://packages.termux.dev/apt/termux-main/pool/main/liba/libandroid-shmem/libandroid-shmem_0.7_x86_64.deb) | `ffa9e4c87467b158b148d0ff92dda796aa038276c2075af3269cdcdb06f25797` |

## Native Payloads (Packaged in flet-x11)

Termux:X11's Xlorie X server (`libXlorie.so`), its Android UI and the bundled
xkb/font data are vendored from the pinned upstream Termux:X11 commit and
nightly APK by the flet-x11 extension (github.com/Nwokike/flet-x11):

| Component | Version | License | Upstream Source |
|---|---|---|---|
| `Termux:X11` (lorie Java UI + `libXlorie.so`, arm64-v8a/x86_64) | 1.03.01-cde380c | GPL-3.0 | https://github.com/termux/termux-x11 |
| `xorg-xkbcomp` (the X server invokes it at startup) | 1.5.0 | MIT | https://gitlab.freedesktop.org/xorg/app/xkbcomp |
| `libX11` / `libxcb` / `libXau` / `libXdmcp` / `libxkbfile` (xkbcomp closure) | 1.8.14 / 1.17.0 / 1.0.12 / 1.1.5 / 1.2.0 | MIT | https://gitlab.freedesktop.org/xorg/lib |
| `libandroid-support` (Termux compatibility) | 29 | Apache-2.0 | https://github.com/termux/libandroid-support |
| `xkeyboard-config` | 2.49 | MIT | https://gitlab.freedesktop.org/xkeyboard-config/xkeyboard-config |
| `xorg-fonts-misc` (Latin subset) | 1.0.4 | X11 / MIT | https://gitlab.freedesktop.org/xorg/font/misc-misc |
| `ttf-dejavu` (Sans, Sans Bold, Sans Mono) | 2.37 | Bitstream Vera / Public Domain | https://dejavu-fonts.github.io |

The complete corresponding source, the adaptation patch and the pinned
upstream APK are published in the flet-x11 repository.

## Native Payloads (Packaged in flet-pulseaudio)

PulseAudio with Termux's Android audio modules (AAudio sink, OpenSL ES
sink/source, native-protocol-tcp) and its runtime closure:

| Package | Version | License | Upstream Source | Termux Pool URL | SHA-256 |
|---|---|---|---|---|---|
| `pulseaudio` | 17.0-5 | GPL-2.0-or-later | [pulseaudio](https://www.freedesktop.org/wiki/Software/PulseAudio) | [pool/main/p/pulseaudio/pulseaudio_17.0-5_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/p/pulseaudio/pulseaudio_17.0-5_aarch64.deb) | `4e110e32007fee5aaf67cfa2f35ae67c11ed53f45da857d0def426e2ca66f8c8` |
| `libltdl` | 2.6.2 | LGPL-2.1-or-later | [libltdl](https://packages.termux.com) | [pool/main/libl/libltdl/libltdl_2.6.2_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libl/libltdl/libltdl_2.6.2_aarch64.deb) | `7b4643fe9d0ab42c0c3c8a1018640816bdb43d422f2268a5e4ea80675624f539` |
| `dbus` | 1.16.6 | GPL-2.0-or-later / AFL-2.1 | [dbus](https://www.freedesktop.org/wiki/Software/dbus) | [pool/main/d/dbus/dbus_1.16.6_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/d/dbus/dbus_1.16.6_aarch64.deb) | `7fdc2d7891b80504808e762e010aff221555f7e7b66ad89b3a19e56add490e1b` |
| `libiconv` | 1.19.1 | LGPL-2.1-or-later | [libiconv](https://packages.termux.com) | [pool/main/libi/libiconv/libiconv_1.19.1_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libi/libiconv/libiconv_1.19.1_aarch64.deb) | `a1c6323eff4f660e16ae6f5832356444b3269c19a4f61146355a49e7c4be5ed1` |
| `libandroid-execinfo` | 0.1-3 | BSD-2-Clause | [libandroid-execinfo](https://packages.termux.com) | [pool/main/liba/libandroid-execinfo/libandroid-execinfo_0.1-3_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/liba/libandroid-execinfo/libandroid-execinfo_0.1-3_aarch64.deb) | `725dd2c6da7fc96e860fcc928e18aa9fb0e85e0bdcaf4f8ce0f0654ca6860fc2` |
| `libsndfile` | 1.2.2-3 | LGPL-2.1-or-later | [libsndfile](https://libsndfile.github.io/libsndfile) | [pool/main/libs/libsndfile/libsndfile_1.2.2-3_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libs/libsndfile/libsndfile_1.2.2-3_aarch64.deb) | `1e1fb77b14ec26f3ff6ded069e9ec816ab7535ae5d074122c6727b0f59d8aff3` |
| `libsoxr` | 0.1.3-8 | LGPL-2.1-or-later | [libsoxr](https://sourceforge.net/projects/soxr) | [pool/main/libs/libsoxr/libsoxr_0.1.3-8_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libs/libsoxr/libsoxr_0.1.3-8_aarch64.deb) | `a1c5f66aae3b9900e9a492b43901b2b98586870c7905feb9f3c835cc9af464be` |
| `speexdsp` | 1.2.1-1 | BSD-3-Clause | [speexdsp](https://gitlab.xiph.org/xiph/speexdsp) | [pool/main/s/speexdsp/speexdsp_1.2.1-1_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/s/speexdsp/speexdsp_1.2.1-1_aarch64.deb) | `21cd5d122a8d24dffb9b2926dff7059f8f42cde7c5a91f27ea5c9b4f40356be0` |
| `libflac` | 1.5.0-1 | BSD-3-Clause | [libflac](https://packages.termux.com) | [pool/main/libf/libflac/libflac_1.5.0-1_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libf/libflac/libflac_1.5.0-1_aarch64.deb) | `d1d6fcac6fd6d15c36f34464cb01d5e2140e321d8448dfc396cd7eb1536b1f6c` |
| `libvorbis` | 1.3.7-4 | BSD-3-Clause | [libvorbis](https://packages.termux.com) | [pool/main/libv/libvorbis/libvorbis_1.3.7-4_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libv/libvorbis/libvorbis_1.3.7-4_aarch64.deb) | `6bfd70c4b570b85594bd06116b75a6f8109ec58cbc123e938b630a6eefdedf4e` |
| `libopus` | 1.6.1 | BSD-3-Clause | [libopus](https://opus-codec.org) | [pool/main/libo/libopus/libopus_1.6.1_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libo/libopus/libopus_1.6.1_aarch64.deb) | `005a9335ce0ec0f510bbe6e0229c901d6f920cc375fcda56461e96cef70f8ff0` |
| `libogg` | 1.3.6-1 | BSD-3-Clause | [libogg](https://packages.termux.com) | [pool/main/libo/libogg/libogg_1.3.6-1_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libo/libogg/libogg_1.3.6-1_aarch64.deb) | `4f1700a532f251ad3600f44f88cd764f1f6b0542d3343391117944b47a92802d` |
| `libmpg123` | 1.33.7 | LGPL-2.1-or-later | [libmpg123](https://packages.termux.com) | [pool/main/libm/libmpg123/libmpg123_1.33.7_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libm/libmpg123/libmpg123_1.33.7_aarch64.deb) | `883b104faae53820b2e758363300ccf99e28f627a263d766af61ae07b73b07b3` |
| `libmp3lame` | 4.0-1 | LGPL-2.0-or-later | [libmp3lame](https://packages.termux.com) | [pool/main/libm/libmp3lame/libmp3lame_4.0-1_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libm/libmp3lame/libmp3lame_4.0-1_aarch64.deb) | `59f70ad8885578063bcbea3b11e74fb69e2416ca036b47aa255c1fa4f074565e` |

## Native Payloads (Packaged in flet-qemu)

QEMU user-mode emulators (all four non-host architectures) and their full
runtime closure (glib, gnutls, pixman, libc++ and friends — the shared-library
set the old Xvnc payload used to provide). QEMU is GPL-2.0; the written offer
above covers it:

| Package | Version | License | Upstream Source | Termux Pool URL | SHA-256 |
|---|---|---|---|---|---|
| `glib` | 2.90.2 | LGPL-2.1-or-later | [glib](https://github.com/termux/termux-packages) | [glib_2.90.2_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/g/glib/glib_2.90.2_aarch64.deb) | `22237d7b0df4e65a81c0bb68767ebec4fbf5769dbb2849217ecfd8bf25ed11f4` |
| `pcre2` | 10.49 | BSD-3-Clause | [pcre2](https://github.com/termux/termux-packages) | [pcre2_10.49_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/p/pcre2/pcre2_10.49_aarch64.deb) | `c27995e5f52b8ecc9b8b3e662eb08e49f82a18bfd3f34343936acc7b23964724` |
| `libdw` | 0.197 | GPL-2.0-or-later / LGPL-3.0-or-later | [libdw](https://github.com/termux/termux-packages) | [libdw_0.197_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libd/libdw/libdw_0.197_aarch64.deb) | `6c25c05cbba67671238434306ca5e55444d29c9b425600a710618a189d4f9ebb` |
| `libelf` | 0.197 | GPL-2.0-or-later / LGPL-3.0-or-later | [libelf](https://github.com/termux/termux-packages) | [libelf_0.197_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libe/libelf/libelf_0.197_aarch64.deb) | `c47ee2eee8450274f22218307b31471b76113b2825d3c69a5fdc47180cd68c13` |
| `liblzma` | 5.8.5 | 0BSD / LGPL-2.1-or-later | [liblzma](https://github.com/termux/termux-packages) | [liblzma_5.8.5_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libl/liblzma/liblzma_5.8.5_aarch64.deb) | `941f2d822b81dd649ff921d14c024f7823ae55d9ddb085292634a9eb430b0de7` |
| `argp` | 1.5.0-1 | GPL-2.0-or-later | [argp](https://github.com/termux/termux-packages) | [argp_1.5.0-1_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/a/argp/argp_1.5.0-1_aarch64.deb) | `4096bfb8cba379efc3699e94e1cee400e72c274d734b5c1ed5f274ec42003405` |
| `json-c` | 0.19 | MIT | [json-c](https://github.com/termux/termux-packages) | [json-c_0.19_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/j/json-c/json-c_0.19_aarch64.deb) | `894fef1e1001807e862f909cd5645dbb51bc77434779124f69178efe13690655` |
| `libgnutls` | 3.8.14 | LGPL-2.1-or-later | [libgnutls](https://github.com/termux/termux-packages) | [libgnutls_3.8.14_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libg/libgnutls/libgnutls_3.8.14_aarch64.deb) | `bbbf782408c4e006fab1267e75ad1f1380ecffba1075c830362566b2a6dd77f5` |
| `libnettle` | 4.0+really3.10.2 | LGPL-2.1-or-later | [libnettle](https://github.com/termux/termux-packages) | [libnettle_4.0+really3.10.2_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libn/libnettle/libnettle_4.0+really3.10.2_aarch64.deb) | `f2d2a84083e66beab642e88496eb16976ccdb12d1278466e687f01431db8a5fb` |
| `libgmp` | 6.3.0-2 | LGPL-3.0-or-later | [libgmp](https://github.com/termux/termux-packages) | [libgmp_6.3.0-2_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libg/libgmp/libgmp_6.3.0-2_aarch64.deb) | `5a3c1325638946ca212ddcb89bffb2c4459b4c90757d6e69f820e176534037fa` |
| `libpixman` | 0.46.4-1 | MIT | [libpixman](https://github.com/termux/termux-packages) | [libpixman_0.46.4-1_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libp/libpixman/libpixman_0.46.4-1_aarch64.deb) | `364b8c82ff68f8513930e5d413459fb7c52eccc7ba75a97a8c5a38760eee8d33` |
| `zlib` | 1.4 | Zlib | [zlib](https://github.com/termux/termux-packages) | [zlib_1.4_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/z/zlib/zlib_1.4_aarch64.deb) | `e3027565ae50bcd8ba5113c988b589754ae192c9cc3e6afbe3e4ed7c06b2598e` |
| `zstd` | 1.6.0 | BSD-3-Clause | [zstd](https://github.com/termux/termux-packages) | [zstd_1.6.0_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/z/zstd/zstd_1.6.0_aarch64.deb) | `c487af7d68664585cc5187330acc7a7a054614cb742fcbb1d8a62e214bb3368a` |
| `libbz2` | 1.0.8-8 | BSD-4-Clause | [libbz2](https://github.com/termux/termux-packages) | [libbz2_1.0.8-8_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libb/libbz2/libbz2_1.0.8-8_aarch64.deb) | `4335d7f060650b0aabef545d1334c2f9f280223d5962e13c24a00ec934b794ba` |
| `libffi` | 3.8.3 | MIT | [libffi](https://github.com/termux/termux-packages) | [libffi_3.8.3_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libf/libffi/libffi_3.8.3_aarch64.deb) | `b02d4d1ce52c70c621f2c550d4b79b465b5ab4b89a0f29719657ccef946de73b` |
| `libiconv` | 1.19.1 | LGPL-2.1-or-later | [libiconv](https://github.com/termux/termux-packages) | [libiconv_1.19.1_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libi/libiconv/libiconv_1.19.1_aarch64.deb) | `a1c6323eff4f660e16ae6f5832356444b3269c19a4f61146355a49e7c4be5ed1` |
| `libandroid-support` | 29-1 | Apache-2.0 | [libandroid-support](https://github.com/termux/termux-packages) | [libandroid-support_29-1_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/liba/libandroid-support/libandroid-support_29-1_aarch64.deb) | `f2f145d6135ad4843ac9670153be3e3944dc1e6f1736d46d2306c28f2b86f517` |
| `openssl` | 1:3.6.5 | Apache-2.0 | [openssl](https://github.com/termux/termux-packages) | [openssl_1:3.6.5_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/o/openssl/openssl_1%3A3.6.5_aarch64.deb) | `a2fb7856875e63ef6b90442752e05974813372c3ca86d2513a78ea43c67a0f8b` |
| `libc++` | 30 | Apache-2.0 (LLVM exception) | [libc++](https://github.com/termux/termux-packages) | [libc++_30_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libc/libc++/libc++_30_aarch64.deb) | `53d0b84a7ba7459024257cb94d5b136fe13ef858567f65a8064b35950799f2ca` |
| `p11-kit` | 0.26.6 | BSD-3-Clause | [p11-kit](https://github.com/termux/termux-packages) | [p11-kit_0.26.6_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/p/p11-kit/p11-kit_0.26.6_aarch64.deb) | `e6a305edbfcf6a907bd1f09bedbcbbb06ca7784116300bd297a769c971595424` |
| `libidn2` | 2.3.8-1 | GPL-2.0-or-later / LGPL-3.0-or-later | [libidn2](https://github.com/termux/termux-packages) | [libidn2_2.3.8-1_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libi/libidn2/libidn2_2.3.8-1_aarch64.deb) | `a450a1ba25759ebf78738484a3efee316c51a1fe7bafb0b01a68e2c058a91020` |
| `libunistring` | 1.5 | MIT OR LGPL-3.0-or-later | [libunistring](https://github.com/termux/termux-packages) | [libunistring_1.5_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libu/libunistring/libunistring_1.5_aarch64.deb) | `8853ca1421d6472046a0683d53084b26db1caa50a3aa2bf6422a1276c7dba69b` |
| `libtasn1` | 4.21.0 | LGPL-2.1-or-later | [libtasn1](https://github.com/termux/termux-packages) | [libtasn1_4.21.0_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/libt/libtasn1/libtasn1_4.21.0_aarch64.deb) | `1d02de3a7e5ef4ff7d893597091176b8ddf135f1ddfacff951f76c18711a7342` |
| `qemu-user-aarch64` | 1:11.1.4 | GPL-2.0-or-later | [qemu](https://www.qemu.org) | [qemu-user-aarch64_1:11.1.4_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/q/qemu-user-aarch64/qemu-user-aarch64_1%3A11.1.4_aarch64.deb) | `aa04e74cf24d150c0524f2e6c33330d6225453305fbe71ebacdb6dd03e4aa76e` |
| `qemu-user-arm` | 1:11.1.4 | GPL-2.0-or-later | [qemu](https://www.qemu.org) | [qemu-user-arm_1:11.1.4_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/q/qemu-user-arm/qemu-user-arm_1%3A11.1.4_aarch64.deb) | `504b22b1e3c4524c1c60d057ad60ac917d301a4008f63d7378980880cdb20173` |
| `qemu-user-i386` | 1:11.1.4 | GPL-2.0-or-later | [qemu](https://www.qemu.org) | [qemu-user-i386_1:11.1.4_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/q/qemu-user-i386/qemu-user-i386_1%3A11.1.4_aarch64.deb) | `63d550f06cebdd98cf79cc1b7c407d4d489465c4210c951474cdbeb8c3091f97` |
| `qemu-user-riscv64` | 1:11.1.4 | GPL-2.0-or-later | [qemu](https://www.qemu.org) | [qemu-user-riscv64_1:11.1.4_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/q/qemu-user-riscv64/qemu-user-riscv64_1%3A11.1.4_aarch64.deb) | `45395eaa9e5f5937ec1852b75915d590f309c201f815cbc87bcea03764903359` |
| `qemu-user-x86-64` | 1:11.1.4 | GPL-2.0-or-later | [qemu](https://www.qemu.org) | [qemu-user-x86-64_1:11.1.4_aarch64.deb](https://packages.termux.dev/apt/termux-main/pool/main/q/qemu-user-x86-64/qemu-user-x86-64_1%3A11.1.4_aarch64.deb) | `80b6662e1096a2b09b48a31a98b432f710e20ae0de72bf087d83b0ec0d05a593` |

## Python Dependencies

| Package | License | Upstream |
|---|---|---|
| `proot-distro` | GPL-3.0-only | https://github.com/termux/proot-distro |
| `flet` | Apache-2.0 | https://github.com/flet-dev/flet |
| `flet-ads` | Apache-2.0 | https://github.com/flet-dev/flet |
| `flet-terminal` | MIT | https://github.com/Nwokike/flet-terminal |
| `flet-notifications` | Apache-2.0 | https://github.com/flet-dev/flet |
| `flet-x11` (Termux:X11/Xlorie native display) | GPL-3.0-only | https://github.com/Nwokike/flet-x11 |
| `pyjnius` (Android Activity bridge used by flet-x11) | MIT | https://github.com/kivy/pyjnius |
| `flet-audio-recorder` | Apache-2.0 | https://github.com/flet-dev/flet |
| `aiohappyeyeballs` | PSF-2.0 | https://github.com/aio-libs/aiohappyeyeballs |
| `aiosignal` | Apache-2.0 | https://github.com/aio-libs/aiosignal |
| `attrs` | MIT | https://github.com/python-attrs/attrs |
| `frozenlist` | Apache-2.0 | https://github.com/aio-libs/frozenlist |
| `multidict` | Apache-2.0 | https://github.com/aio-libs/multidict |
| `propcache` | Apache-2.0 | https://github.com/aio-libs/propcache |
| `yarl` | Apache-2.0 | https://github.com/aio-libs/yarl |
| `httpx` | BSD-3-Clause | https://github.com/encode/httpx |
| `httpcore` | BSD-3-Clause | https://github.com/encode/httpcore |
| `h11` | MIT | https://github.com/python-hyper/h11 |
| `anyio` | MIT | https://github.com/agronholm/anyio |
| `msgpack` | Apache-2.0 | https://github.com/msgpack/msgpack-python |
| `certifi` | MPL-2.0 | https://github.com/certifi/python-certifi |
| `idna` | BSD-3-Clause | https://github.com/kjd/idna |
| `typing-extensions` | PSF-2.0 | https://github.com/python/typing_extensions |
| `six` | MIT | https://github.com/benjaminp/six |
| `repath` | MIT | https://github.com/nickstenning/repath |
| `oauthlib` (flet OAuth support) | BSD-3-Clause | https://github.com/oauthlib/oauthlib |
| `tzdata` (flet-notifications) | Apache-2.0 | https://github.com/python/tzdata |

## License Texts

Complete license texts for all included software components are provided in the
`LICENSES/` directory and within the app under Settings → About → Open-source licenses.


#!/usr/bin/env python3
"""Build the flet-qemu wheel: Termux's QEMU user-mode emulators repackaged.

Why: proot-distro runs foreign-architecture containers through `proot -q
qemu-<arch>`, locating the interpreter with `shutil.which("qemu-<arch>")`.
Bundling the emulators (all four non-host arches) lets an arm64 phone run
amd64/i386/armv7/riscv64 Linux images — and an x86_64 device run aarch64 etc.

The Termux binaries are dynamically linked (glib, libdw, libgnutls, libpixman,
libandroid-shmem), so this wheel also ships the closure NOT already provided by
flet-xvnc/flet-proot: glib(+pcre2), libdw(+libelf, liblzma), libjson-c.

AGP only packages files named lib*.so, so each emulator ships as
opt/lib/<jni>/libqemu-<arch>.so and every DT_NEEDED/SONAME that names a
versioned soname is rewritten IN PLACE to the bare shipped name (the same
trick the xvnc/proot builders use — replacements are length-checked).

Usage: uv run python scripts/build_flet_qemu_wheel.py --out wheels
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import io
import re
import tarfile
import urllib.request
import zipfile
from pathlib import Path

from elf_tools import ALIGN_16K, elf_info, unmet_needed

DIST_NAME = "flet_qemu"
QEMU_VERSION = "11.1.4"
BUILD_TAG = "2"
TIMEOUT = 120.0
UA = "kiri-flet-qemu-wheel-builder/1.0 (+https://github.com/Nwokike/proot-distro)"

POOL = "https://packages.termux.dev/apt/termux-main/pool/main"

# Emulator payload per Android ABI: every non-host Linux arch (owner decision:
# all four, ~2.3 MB compressed total).
_EMULATORS = {
    "aarch64": {
        "jni": "arm64-v8a",
        "platform": "arm64_v8a",
        "pkgs": ("qemu-user-x86-64", "qemu-user-i386", "qemu-user-arm", "qemu-user-riscv64"),
    },
    "x86_64": {
        "jni": "x86_64",
        "platform": "x86_64",
        "pkgs": ("qemu-user-aarch64", "qemu-user-i386", "qemu-user-arm", "qemu-user-riscv64"),
    },
}

# Versions + pins (read from the Termux Packages index, 2026-11-14).
_VERSIONS = {
    "qemu-user-x86-64": "1:11.1.4",
    "qemu-user-i386": "1:11.1.4",
    "qemu-user-arm": "1:11.1.4",
    "qemu-user-riscv64": "1:11.1.4",
    "qemu-user-aarch64": "1:11.1.4",
    "glib": "2.90.2",
    "pcre2": "10.49",
    "libdw": "0.197",
    "libelf": "0.197",
    "liblzma": "5.8.5",
    "argp": "1.5.0-1",
    "json-c": "0.19",
    "libgnutls": "3.8.14",
    "libnettle": "4.0+really3.10.2",
    "libgmp": "6.3.0-2",
    "libpixman": "0.46.4-1",
    "zlib": "1.4",
    "zstd": "1.6.0",
    "libbz2": "1.0.8-8",
    "libffi": "3.8.2",
    "libiconv": "1.19.1",
    "libandroid-support": "29-1",
    "openssl": "1:3.6.5",
    "libc++": "30",
    "p11-kit": "0.26.6",
    "libidn2": "2.3.8-1",
    "libunistring": "1.5",
    "libtasn1": "4.21.0",
}
_POOL_DIRS = {
    "qemu-user-x86-64": "q/qemu-user-x86-64",
    "qemu-user-i386": "q/qemu-user-i386",
    "qemu-user-arm": "q/qemu-user-arm",
    "qemu-user-riscv64": "q/qemu-user-riscv64",
    "qemu-user-aarch64": "q/qemu-user-aarch64",
    "glib": "g/glib",
    "pcre2": "p/pcre2",
    "libdw": "libd/libdw",
    "libelf": "libe/libelf",
    "liblzma": "libl/liblzma",
    "argp": "a/argp",
    "json-c": "j/json-c",
    "libgnutls": "libg/libgnutls",
    "libnettle": "libn/libnettle",
    "libgmp": "libg/libgmp",
    "libpixman": "libp/libpixman",
    "zlib": "z/zlib",
    "zstd": "z/zstd",
    "libbz2": "libb/libbz2",
    "libffi": "libf/libffi",
    "libiconv": "libi/libiconv",
    "libandroid-support": "liba/libandroid-support",
    "openssl": "o/openssl",
    "libc++": "libc/libc++",
    "p11-kit": "p/p11-kit",
    "libidn2": "libi/libidn2",
    "libunistring": "libu/libunistring",
    "libtasn1": "libt/libtasn1",
}
_SHA = {
    "aarch64": {
        "qemu-user-x86-64": "80b6662e1096a2b09b48a31a98b432f710e20ae0de72bf087d83b0ec0d05a593",
        "qemu-user-i386": "63d550f06cebdd98cf79cc1b7c407d4d489465c4210c951474cdbeb8c3091f97",
        "qemu-user-arm": "504b22b1e3c4524c1c60d057ad60ac917d301a4008f63d7378980880cdb20173",
        "qemu-user-riscv64": "45395eaa9e5f5937ec1852b75915d590f309c201f815cbc87bcea03764903359",
        "qemu-user-aarch64": "aa04e74cf24d150c0524f2e6c33330d6225453305fbe71ebacdb6dd03e4aa76e",
        "glib": "22237d7b0df4e65a81c0bb68767ebec4fbf5769dbb2849217ecfd8bf25ed11f4",
        "pcre2": "c27995e5f52b8ecc9b8b3e662eb08e49f82a18bfd3f34343936acc7b23964724",
        "libdw": "6c25c05cbba67671238434306ca5e55444d29c9b425600a710618a189d4f9ebb",
        "libelf": "c47ee2eee8450274f22218307b31471b76113b2825d3c69a5fdc47180cd68c13",
        "liblzma": "941f2d822b81dd649ff921d14c024f7823ae55d9ddb085292634a9eb430b0de7",
        "argp": "4096bfb8cba379efc3699e94e1cee400e72c274d734b5c1ed5f274ec42003405",
        "json-c": "894fef1e1001807e862f909cd5645dbb51bc77434779124f69178efe13690655",
        "libgnutls": "bbbf782408c4e006fab1267e75ad1f1380ecffba1075c830362566b2a6dd77f5",
        "libnettle": "f2d2a84083e66beab642e88496eb16976ccdb12d1278466e687f01431db8a5fb",
        "libgmp": "5a3c1325638946ca212ddcb89bffb2c4459b4c90757d6e69f820e176534037fa",
        "libpixman": "364b8c82ff68f8513930e5d413459fb7c52eccc7ba75a97a8c5a38760eee8d33",
        "zlib": "e3027565ae50bcd8ba5113c988b589754ae192c9cc3e6afbe3e4ed7c06b2598e",
        "zstd": "c487af7d68664585cc5187330acc7a7a054614cb742fcbb1d8a62e214bb3368a",
        "libbz2": "4335d7f060650b0aabef545d1334c2f9f280223d5962e13c24a00ec934b794ba",
        "libffi": "24e32ef321a2c8969cece066422d94928b1062f8fb4ed44b2e3d55bd85903863",
        "libiconv": "a1c6323eff4f660e16ae6f5832356444b3269c19a4f61146355a49e7c4be5ed1",
        "libandroid-support": "f2f145d6135ad4843ac9670153be3e3944dc1e6f1736d46d2306c28f2b86f517",
        "openssl": "a2fb7856875e63ef6b90442752e05974813372c3ca86d2513a78ea43c67a0f8b",
        "libc++": "53d0b84a7ba7459024257cb94d5b136fe13ef858567f65a8064b35950799f2ca",
        "p11-kit": "e6a305edbfcf6a907bd1f09bedbcbbb06ca7784116300bd297a769c971595424",
        "libidn2": "a450a1ba25759ebf78738484a3efee316c51a1fe7bafb0b01a68e2c058a91020",
        "libunistring": "8853ca1421d6472046a0683d53084b26db1caa50a3aa2bf6422a1276c7dba69b",
        "libtasn1": "1d02de3a7e5ef4ff7d893597091176b8ddf135f1ddfacff951f76c18711a7342",
    },
    "x86_64": {
        "qemu-user-x86-64": "5b51cda13ec53830f180e87af9615d9197e9c9a50fc87785a92cddbe72853765",
        "qemu-user-i386": "400707c970b1c8ad66045b202ada132c15a356fde8111f546ceb8667c6fa0a44",
        "qemu-user-arm": "e2dccae7b510b6281ee81b676747b9ae297de104ebb0e47031d2c14408e4bd84",
        "qemu-user-riscv64": "2d5037c7f19059068a1f454a3ef3e978cc4083fefd2e63a9f966b791654446ba",
        "qemu-user-aarch64": "243b477c782b386bc13da02138484c0784cc106a58606074b8d1d4a5f0cdab5f",
        "glib": "9e9b3523dcec6d532f6c9bb012a9fe1ddd5cf93cd4db5d50a5fa814c4cd281aa",
        "pcre2": "4a6f66ac12565342897ce9b5cd11ba8ce6fce1fd1a91ae679c3468d7fc2ee541",
        "libdw": "09b39adff368fe66353df537b993a66ac0384c6e4eafb03a7577545cac64723f",
        "libelf": "22446e45c0d033c3c020b02151bff4f72e21cfa49bf9b827b4242836ff0b25f1",
        "liblzma": "20dc2c751cea414312fb1e06c9835e0c31f7ad7a57643745d78fe133878c49f7",
        "argp": "7e6521f6bcb2bb76ab3db95c883fc70db536765a3f0d38fcbca3695a6d2ac60e",
        "json-c": "3817e1da4df01e43bf471ece32a8ae36327a3e56e293ec140a722de9aeb3d672",
        "libgnutls": "2043951a25aabb28b5580964caf04402d2f32a445ece4619ea5a8c75132ecc44",
        "libnettle": "e754086e59615e260bdb24b8000732a3eaedefa40c8c11e30a30a9c22877e815",
        "libgmp": "743e742d1d2900bffecf17e85487c830df871653bcdaede223425d2c62ac1b49",
        "libpixman": "169e3ce2e2adf1cbb51c39fc7e7e2532f519b3e5362fef24e895d6c98e82a8f5",
        "zlib": "55ab8f16e492d6ed03c2e2bf701af52cf54a313442dd7adedd3d6f3e3eba2e4f",
        "zstd": "ca9b36002f306ce1f442867f778276eb9c3b7ce81e5f9ef61c6e03efbaf6b041",
        "libbz2": "f6f81d38a40c1626202da1e87727e5a3e6de296b1c0eb252af8948646b164ca0",
        "libffi": "f1163fccc2c7d51d0036c451b7e180215287aef4e768321b133f17f9de1b15bb",
        "libiconv": "3eb0c454676ad24d26c79601721b2eb3f9485c611ad0179fb86b17229344f46d",
        "libandroid-support": "665900760c05959ec076082a0941f05bd452f301e5a70bdfa7383fd3404d44d5",
        "openssl": "540f144592d23d35672976e175ede1b5d8cf464f153f646df5d4e6dcd8491a15",
        "libc++": "c9bcd9a8067a19c9c0e4893a72d314a2e37d6b67ce8dd05c67b9bbacad044b4f",
        "p11-kit": "6fa55cdc0fb71c3f805a2362427d2063d319309baa4e4c3e8b243c8d8894d607",
        "libidn2": "4f4f91f5bc8b7b215f153fb96808f75b55a86c6e8ec66ff3286b859cb6048500",
        "libunistring": "261efedb55f20f18ea943a78f35d89791a4805e80684bdab39dc15a8f9a93af8",
        "libtasn1": "1680378db0b5350d563783eb29ffe7c2397e204c8ab031047cfc3316e61b879b",
    },
}

# Ship-name renames for the dependency closure: real soname -> bare lib*.so.
_BARE_LIBS = {
    "libglib-2.0.so": ("glib", "libglib-2.0.so.0"),
    "libgmodule-2.0.so": ("glib", "libgmodule-2.0.so.0"),
    "libgobject-2.0.so": ("glib", "libgobject-2.0.so.0"),
    "libgthread-2.0.so": ("glib", "libgthread-2.0.so.0"),
    "libpcre2-8.so": ("pcre2", "libpcre2-8.so.0"),
    "libdw.so": ("libdw", "libdw.so.1"),
    "libelf.so": ("libelf", "libelf.so.1"),
    "liblzma.so": ("liblzma", "liblzma.so.5"),
    "libjson-c.so": ("json-c", "libjson-c.so.5"),
    "libargp.so": ("argp", "libargp.so"),
    # Shared-library closure that the old Xvnc wheel used to provide. QEMU (and
    # PulseAudio's libc++_shared dependency) now ship it themselves so the Xvnc
    # wheel can be removed completely.
    "libgnutls.so": ("libgnutls", "libgnutls.so.30"),
    "libnettle.so": ("libnettle", "libnettle.so.8"),
    "libhogweed.so": ("libnettle", "libhogweed.so.6"),
    "libgmp.so": ("libgmp", "libgmp.so.10"),
    "libpixman-1.so": ("libpixman", "libpixman-1.so.0"),
    "libz.so": ("zlib", "libz.so.1"),
    "libzstd.so": ("zstd", "libzstd.so.1"),
    "libbz2.so": ("libbz2", "libbz2.so.1.0"),
    "libffi.so": ("libffi", "libffi.so.8"),
    "libiconv.so": ("libiconv", "libiconv.so.2"),
    "libandroid-support.so": ("libandroid-support", "libandroid-support.so"),
    "libc++_shared.so": ("libc++", "libc++_shared.so"),
    "libcrypto.so": ("openssl", "libcrypto.so.3"),
    "libp11-kit.so": ("p11-kit", "libp11-kit.so.0"),
    "libidn2.so": ("libidn2", "libidn2.so.0"),
    "libunistring.so": ("libunistring", "libunistring.so.5"),
    "libtasn1.so": ("libtasn1", "libtasn1.so.6"),
}

# Sonames whose DT_NEEDED entries are rewritten to the bare names shipped by
# this wheel (or provided by flet-proot / the Flet runtime). The Xvnc wheel is
# gone; QEMU ships the shared-library closure itself.
_EXTERNAL_NEEDED = {
    "libgnutls.so.30": "libgnutls.so",
    "libnettle.so.8": "libnettle.so",
    "libhogweed.so.6": "libhogweed.so",
    "libgmp.so.10": "libgmp.so",
    "libpixman-1.so.0": "libpixman-1.so",
    "libz.so.1": "libz.so",
    "libzstd.so.1": "libzstd.so",
    "libbz2.so.1.0": "libbz2.so",
    "libffi.so.8": "libffi.so",
    "libiconv.so.2": "libiconv.so",
    "libandroid-support.so": "libandroid-support.so",
    "libandroid-shmem.so": "libandroid-shmem.so",
    "libc++_shared.so": "libc++_shared.so",
    "libcrypto.so.3": "libcrypto.so",
}

_NEEDED_REWRITES: tuple[tuple[bytes, bytes], ...] = tuple(
    (soname.encode() + b"\0", bare.encode() + b"\0" + b"\0" * (len(soname) - len(bare)))
    for soname, bare in {**_EXTERNAL_NEEDED, **{v[1]: k for k, v in _BARE_LIBS.items()}}.items()
    if len(bare) <= len(soname)
)


def _fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return resp.read()


def _parse_ar(blob: bytes) -> dict[str, bytes]:
    if not blob.startswith(b"!<arch>\n"):
        raise SystemExit("not an ar archive (bad magic)")
    members: dict[str, bytes] = {}
    off = 8
    while off + 60 <= len(blob):
        header = blob[off : off + 60]
        name = header[0:16].decode("ascii", "replace").strip().rstrip("/")
        size = int(header[48:58].decode("ascii").strip() or "0")
        data = blob[off + 60 : off + 60 + size]
        if len(data) != size:
            raise SystemExit(f"truncated ar member {name!r}")
        members[name] = data
        off += 60 + size + (size % 2)
    return members


def _deb_payloads(deb_blob: bytes) -> dict[str, bytes]:
    data = next((v for k, v in _parse_ar(deb_blob).items() if k.startswith("data.tar")), None)
    if data is None:
        raise SystemExit("no data.tar.* member in .deb")
    out: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tar:
        for m in tar:
            if m.isfile():
                f = tar.extractfile(m)
                if f is not None:
                    out[m.name.lstrip("./")] = f.read()
    return out


def _deb_url(arch: str, pkg: str) -> str:
    directory = _POOL_DIRS[pkg]
    filename = f"{pkg}_{_VERSIONS[pkg]}_{arch}.deb"
    encoded = filename.replace(":", "%3A")
    return f"{POOL}/{directory}/{encoded}", filename


def _rewrite(blob: bytes) -> bytes:
    for old, new in _NEEDED_REWRITES:
        blob = blob.replace(old, new)
    return blob


def _pick(files: dict[str, bytes], suffix: str) -> tuple[str, bytes]:
    hits = [(p, b) for p, b in files.items() if p.endswith(suffix)]
    if len(hits) != 1:
        raise SystemExit(f"expected exactly one {suffix!r}, found {[h[0] for h in hits]}")
    return hits[0]


def _pick_lib(files: dict[str, bytes], bare: str) -> tuple[str, bytes]:
    """The deb ships only the REAL versioned file (libglib-2.0.so.0.9000.1);
    the .so symlinks are stripped by Termux. Match on the bare stem."""
    stem = bare[: -len(".so")]
    # Termux sometimes embeds the version in the stem (libdw-0.197.so).
    pattern = rf"{re.escape(stem)}(-[0-9][0-9.]*)?\.so(\.[0-9]+)*"
    hits = [(p, b) for p, b in files.items() if re.fullmatch(pattern, p.rsplit("/", 1)[-1])]
    if not hits:
        raise SystemExit(f"library {stem}.so* not found")
    hits.sort(key=lambda h: len(h[0].rsplit("/", 1)[-1]))
    return hits[-1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="wheels")
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    for arch, spec in _EMULATORS.items():
        jni = spec["jni"]
        tag = f"py3-none-android_24_{spec['platform']}"
        print(f"── qemu {arch} ({jni}) " + "─" * 30)

        entries: dict[str, bytes] = {}
        pinned: dict[str, tuple[str, str]] = {}

        def fetch_pkg(pkg: str, _arch: str = arch, _pinned: dict = pinned) -> dict[str, bytes]:
            url, filename = _deb_url(_arch, pkg)
            print(f"  fetching {filename} …")
            blob = _fetch(url)
            sha = _SHA[_arch][pkg]
            if not sha:
                got = hashlib.sha256(blob).hexdigest()
                raise SystemExit(
                    f"{pkg} pin missing — verify and record this sha256: {got} ({url})"
                )
            got = hashlib.sha256(blob).hexdigest()
            if got != sha:
                raise SystemExit(f"{filename}: sha256 mismatch\n  expected {sha}\n  got {got}")
            _pinned[pkg] = (url, sha)
            return _deb_payloads(blob)

        # Emulators: usr/bin/qemu-<arch> -> libqemu-<arch>.so
        shipped: set[str] = set()
        for pkg in spec["pkgs"]:
            files = fetch_pkg(pkg)
            binary_arch = pkg.removeprefix("qemu-user-").replace("-", "_")
            _real, blob = _pick(files, f"files/usr/bin/qemu-{binary_arch}")
            name = f"libqemu-{binary_arch}.so"
            blob = _rewrite(blob)
            info = elf_info(blob, name)
            if not info["align"] or info["align"] < ALIGN_16K:
                raise SystemExit(f"{name}: PT_LOAD align {info['align']!r} < 16 KiB")
            entries[f"opt/lib/{jni}/{name}"] = blob
            shipped.add(name)

        # Dependency closure not already in the APK.
        for bare, (pkg, _soname) in _BARE_LIBS.items():
            files = fetch_pkg(pkg)
            _real, blob = _pick_lib(files, bare)
            blob = _rewrite(blob)
            entries[f"opt/lib/{jni}/{bare}"] = blob
            shipped.add(bare)

        # Closure gate: everything a payload needs is either shipped here or
        # provided by the other wheels / the Flet runtime (bare names above).
        external = set(_EXTERNAL_NEEDED.values()) | {
            "libc.so",
            "libm.so",
            "libdl.so",
            "liblog.so",
            "libandroid.so",
        }
        for path, blob in entries.items():
            name = path.rsplit("/", 1)[-1]
            info = elf_info(blob, name)
            missing = unmet_needed(info, shipped | external)
            if missing:
                raise SystemExit(f"{name} needs {missing} — extend _BARE_LIBS/_EXTERNAL_NEEDED")

        entries[f"{DIST_NAME}/__init__.py"] = (
            '"""QEMU user-mode payload for Flet Android apps (Termux repackage)."""\n'
            f"QEMU_VERSION = {QEMU_VERSION!r}\n"
            f"EMULATORS = {[p.removeprefix('qemu-user-').replace('-', '_') for p in spec['pkgs']]!r}\n"
        ).encode()

        dist_info = f"{DIST_NAME}-{QEMU_VERSION}.dist-info"
        entries[f"{dist_info}/METADATA"] = (
            "Metadata-Version: 2.1\n"
            "Name: flet-qemu\n"
            f"Version: {QEMU_VERSION}\n"
            "Summary: QEMU user-mode emulators (Termux repackage) for cross-arch containers\n"
            "Requires-Python: >=3.10\n"
            "License: GPL-2.0-or-later\n"
        ).encode()
        entries[f"{dist_info}/WHEEL"] = (
            "Wheel-Version: 1.0\n"
            "Generator: kiri-flet-qemu-wheel-builder\n"
            "Root-Is-Purelib: false\n"
            f"Tag: {tag}\n"
        ).encode()
        entries[f"{dist_info}/THIRD-PARTY.md"] = (
            "# flet-qemu — third-party components\n\n"
            "Repackages verbatim binaries from the Termux apt repository, pinned "
            "and sha256-verified at build time. QEMU is GPL-2.0-or-later; the "
            "source offer is in the companion app's THIRD-PARTY-SOURCES.md and at "
            "github.com/termux/termux-packages.\n"
        ).encode()

        lines = []
        for name, blob in entries.items():
            digest = base64.urlsafe_b64encode(hashlib.sha256(blob).digest()).rstrip(b"=").decode()
            lines.append(f"{name},sha256={digest},{len(blob)}")
        lines.append(f"{dist_info}/RECORD,,")
        entries[f"{dist_info}/RECORD"] = ("\n".join(lines) + "\n").encode()

        wheel_name = f"{DIST_NAME}-{QEMU_VERSION}-{BUILD_TAG}-{tag}.whl"
        wheel_path = out_dir / wheel_name
        with zipfile.ZipFile(wheel_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for name, blob in sorted(entries.items()):
                zf.writestr(name, blob)
        print(f"  wrote {wheel_name} ({wheel_path.stat().st_size / 1e6:.1f} MB)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

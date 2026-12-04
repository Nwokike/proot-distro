"""Pure checks for the payload wheel builders (no network).

The Xvnc builder is gone: the X server ships in the flet-x11 AAR. The
remaining payload wheels are proot, PulseAudio and QEMU. QEMU now ships the
shared-library closure that Xvnc used to provide (libc++_shared, gnutls, …), so
these tests pin that contract.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_flet_proot_wheel as proot_builder  # noqa: E402
import build_flet_pulseaudio_wheel as pa_builder  # noqa: E402
import build_flet_qemu_wheel as qemu_builder  # noqa: E402

_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def test_proot_platform_tags_are_android_24() -> None:
    for tag in proot_builder.ARCH_TAGS.values():
        assert tag.startswith("py3-none-android_24_")


def test_every_proot_pin_is_a_sha256() -> None:
    for spec in proot_builder._PINNED_SOURCES.values():
        if not isinstance(spec, dict) or "packages" not in spec:
            continue
        for value in spec["packages"].values():
            sha = value[1] if isinstance(value, tuple) else value
            assert _HEX64.match(sha), sha


def test_every_qemu_pin_is_a_sha256() -> None:
    for arch, pins in qemu_builder._SHA.items():
        for pkg, sha in pins.items():
            assert _HEX64.match(sha), f"{arch}/{pkg}: {sha}"


def test_qemu_ships_all_four_non_host_arches_per_abi() -> None:
    for spec in qemu_builder._EMULATORS.values():
        assert len(spec["pkgs"]) == 4
        assert len(set(spec["pkgs"])) == 4


def test_qemu_ships_the_shared_library_closure_xvnc_used_to_provide() -> None:
    """Removing the Xvnc wheel must not break QEMU or PulseAudio: the closure
    is now shipped here, with matching pins/pool dirs."""
    for lib in (
        "libc++_shared.so",
        "libgnutls.so",
        "libnettle.so",
        "libhogweed.so",
        "libgmp.so",
        "libpixman-1.so",
        "libz.so",
        "libzstd.so",
        "libbz2.so",
        "libffi.so",
        "libiconv.so",
        "libandroid-support.so",
        "libcrypto.so",
        "libp11-kit.so",
        "libidn2.so",
        "libunistring.so",
        "libtasn1.so",
    ):
        assert lib in qemu_builder._BARE_LIBS, lib
    for pkg, _real in qemu_builder._BARE_LIBS.values():
        assert pkg in qemu_builder._VERSIONS, pkg
        assert pkg in qemu_builder._POOL_DIRS, pkg
        for arch_pins in qemu_builder._SHA.values():
            assert pkg in arch_pins, pkg


def test_pulseaudio_expects_the_libcpp_provided_by_qemu() -> None:
    assert "libc++_shared.so" in pa_builder._EXTERNAL_SONAMES
    assert "libc++_shared.so" in qemu_builder._BARE_LIBS


def test_every_pulseaudio_pin_is_a_sha256() -> None:
    for spec in pa_builder._PINNED_SOURCES.values():
        for value in spec.get("packages", {}).values():
            if isinstance(value, tuple) and len(value) == 2:
                assert _HEX64.match(value[1]), value[1]

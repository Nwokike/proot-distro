"""Void-style passwd shell repair before proot-distro login."""

from __future__ import annotations

import os

from services import desktop_repairs


def _passwd(root, shell: str) -> None:
    (root / "etc").mkdir(parents=True)
    (root / "etc/passwd").write_text(f"root:x:0:0:root:/root:{shell}\n", encoding="utf-8")


def test_missing_passwd_shell_is_repaired_to_sh(tmp_path):
    root = tmp_path / "rootfs"
    _passwd(root, "/bin/bash")
    (root / "bin").mkdir(parents=True)
    sh = root / "bin/sh"
    sh.write_text("#!/bin/sh\n", encoding="utf-8")
    os.chmod(sh, 0o755)  # noqa: S103

    assert desktop_repairs.ensure_login_shell(root) is True
    assert (root / "etc/passwd").read_text(encoding="utf-8").endswith("/bin/sh\n")
    assert desktop_repairs.ensure_login_shell(root) is False


def test_valid_shell_is_untouched(tmp_path):
    root = tmp_path / "rootfs"
    _passwd(root, "/bin/bash")
    (root / "bin").mkdir(parents=True)
    bash = root / "bin/bash"
    bash.write_text("#!/bin/sh\n", encoding="utf-8")
    os.chmod(bash, 0o755)  # noqa: S103

    assert desktop_repairs.ensure_login_shell(root) is False
    assert (root / "etc/passwd").read_text(encoding="utf-8").endswith("/bin/bash\n")

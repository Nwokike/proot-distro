from pathlib import Path

import pytest

from core import storage_paths
from services import container_files_service


def _container_root(tmp_path, monkeypatch) -> Path:
    rootfs = tmp_path / "containers" / "demo" / "rootfs"
    (rootfs / "docs").mkdir(parents=True)
    monkeypatch.setattr(storage_paths, "containers_dir", lambda: tmp_path / "containers")
    return rootfs


def test_write_file_accepts_a_plain_name(tmp_path, monkeypatch) -> None:
    rootfs = _container_root(tmp_path, monkeypatch)
    target = container_files_service.write_file_bytes("demo", "/docs", "note.txt", b"x")
    assert Path(target) == rootfs / "docs" / "note.txt"
    assert (rootfs / "docs" / "note.txt").read_bytes() == b"x"


def test_write_file_rejects_path_components(tmp_path, monkeypatch) -> None:
    _container_root(tmp_path, monkeypatch)
    for name in ("../escape", "a/b", "a\\b", "..", "."):
        with pytest.raises(ValueError):
            container_files_service.write_file_bytes("demo", "/docs", name, b"x")

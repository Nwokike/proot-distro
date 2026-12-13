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


def test_writes_refuse_a_symlinked_leaf(tmp_path, monkeypatch) -> None:
    """A container symlink must not redirect an upload outside its rootfs."""
    rootfs = _container_root(tmp_path, monkeypatch)
    outside = tmp_path / "host-file"
    outside.write_bytes(b"keep me")
    link = rootfs / "docs" / "loot"
    link.symlink_to(outside)

    with pytest.raises(ValueError, match="symlink"):
        container_files_service.write_file_bytes("demo", "/docs", "loot", b"pwned")
    assert outside.read_bytes() == b"keep me"
    assert link.is_symlink()  # the refusal must not delete the link

    source = tmp_path / "payload.bin"
    source.write_bytes(b"pwned")
    with pytest.raises(ValueError, match="symlink"):
        container_files_service.copy_local_file_in("demo", "/docs", str(source), None, "loot")
    assert outside.read_bytes() == b"keep me"
    assert link.is_symlink()


def test_copy_local_file_in_streams_with_progress(tmp_path, monkeypatch) -> None:
    rootfs = _container_root(tmp_path, monkeypatch)
    monkeypatch.setattr(container_files_service, "_COPY_CHUNK", 64 * 1024)
    source = tmp_path / "cache-name.bin"
    source.write_bytes(b"abc" * 100_000)
    seen: list[tuple[int, int]] = []

    target = container_files_service.copy_local_file_in(
        "demo", "/docs", str(source), lambda done, total: seen.append((done, total)), "movie.mp4"
    )

    assert Path(target) == rootfs / "docs" / "movie.mp4"
    assert (rootfs / "docs" / "movie.mp4").read_bytes() == source.read_bytes()
    assert seen and seen[-1] == (300_000, 300_000)
    assert all(done <= total for done, total in seen)


def test_copy_local_file_in_removes_a_partial_target(tmp_path, monkeypatch) -> None:
    rootfs = _container_root(tmp_path, monkeypatch)
    source = tmp_path / "big.bin"
    source.write_bytes(b"0" * 4096)

    def _fail(_done, _total):
        raise OSError("disk full")

    with pytest.raises(OSError, match="disk full"):
        container_files_service.copy_local_file_in("demo", "/docs", str(source), _fail)

    assert not (rootfs / "docs" / "big.bin").exists()


def test_upload_never_pulls_a_device_file_through_bytes() -> None:
    """with_data=True is web-only; Android must copy from the picked path."""
    source = (
        Path(__file__).resolve().parents[1] / "src" / "screens" / "files" / "upload.py"
    ).read_text(encoding="utf-8")
    assert 'with_data=bool(getattr(page, "web", False))' in source
    assert "ProgressBar" in source and "format_size(done)" in source
    assert "copy_local_file_in" in source
    # Close the upload dialog itself, never whatever sheet is on top.
    assert "dialog.open = False" in source and "page.pop_dialog()" not in source

"""Detected .desktop apps carry a real icon path, with a safe fallback."""

from __future__ import annotations

from pathlib import Path

from services.proot_service import _queries


def _desktop(folder: Path, name: str, body: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(body, encoding="utf-8")


def test_theme_icon_is_resolved_and_svg_wins(tmp_path, monkeypatch):
    root = tmp_path / "rootfs"
    _desktop(
        root / "usr/share/applications",
        "foo.desktop",
        "[Desktop Entry]\nType=Application\nName=Foo\nExec=foo %U\nIcon=foo\n",
    )
    png = root / "usr/share/icons/hicolor/256x256/apps/foo.png"
    png.parent.mkdir(parents=True)
    png.write_bytes(b"png")
    svg = root / "usr/share/icons/hicolor/scalable/apps/foo.svg"
    svg.parent.mkdir(parents=True)
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8")
    monkeypatch.setattr(_queries, "container_rootfs", lambda _container: root)

    apps = _queries.guest_desktop_apps("debian")

    assert apps == [{"label": "Foo", "cmd": "foo", "icon": str(svg.resolve())}]


def test_absolute_icon_path_and_missing_icon(tmp_path, monkeypatch):
    root = tmp_path / "rootfs"
    _desktop(
        root / "usr/share/applications",
        "bar.desktop",
        "[Desktop Entry]\nType=Application\nName=Bar\nExec=bar\nIcon=/usr/share/pixmaps/bar.png\n",
    )
    icon = root / "usr/share/pixmaps/bar.png"
    icon.parent.mkdir(parents=True)
    icon.write_bytes(b"png")
    _desktop(
        root / "usr/share/applications",
        "plain.desktop",
        "[Desktop Entry]\nType=Application\nName=Plain\nExec=plain\n",
    )
    monkeypatch.setattr(_queries, "container_rootfs", lambda _container: root)

    apps = {app["label"]: app for app in _queries.guest_desktop_apps("debian")}

    assert apps["Bar"]["icon"] == str(icon.resolve())
    assert apps["Plain"]["icon"] == ""


def test_icon_escaping_the_rootfs_is_rejected(tmp_path, monkeypatch):
    root = tmp_path / "rootfs"
    outside = tmp_path / "outside.png"
    outside.write_bytes(b"png")
    _desktop(
        root / "usr/share/applications",
        "evil.desktop",
        f"[Desktop Entry]\nType=Application\nName=Evil\nExec=evil\nIcon={outside}\n",
    )
    monkeypatch.setattr(_queries, "container_rootfs", lambda _container: root)

    apps = _queries.guest_desktop_apps("debian")

    assert apps[0]["icon"] == ""

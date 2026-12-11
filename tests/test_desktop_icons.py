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

    assert apps == [
        {
            "label": "Foo",
            "cmd": "foo",
            "icon": str(svg.resolve()),
            "icon_raster": str(png.resolve()),
        }
    ]


def test_svg_only_icon_has_no_raster_candidate(tmp_path, monkeypatch):
    root = tmp_path / "rootfs"
    _desktop(
        root / "usr/share/applications",
        "onlysvg.desktop",
        "[Desktop Entry]\nType=Application\nName=OnlySvg\nExec=onlysvg\nIcon=onlysvg\n",
    )
    svg = root / "usr/share/icons/hicolor/scalable/apps/onlysvg.svg"
    svg.parent.mkdir(parents=True)
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8")
    monkeypatch.setattr(_queries, "container_rootfs", lambda _container: root)
    _queries.clear_icon_index()

    app = _queries.guest_desktop_apps("debian")[0]

    assert app["icon"] == str(svg.resolve())
    assert app["icon_raster"] == ""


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
    _desktop(
        root / "usr/share/applications",
        "svg.desktop",
        "[Desktop Entry]\nType=Application\nName=Svg\nExec=svg\nIcon=/usr/share/pixmaps/plain.svg\n",
    )
    svg = root / "usr/share/pixmaps/plain.svg"
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding="utf-8")
    monkeypatch.setattr(_queries, "container_rootfs", lambda _container: root)

    apps = {app["label"]: app for app in _queries.guest_desktop_apps("debian")}

    assert apps["Bar"]["icon"] == str(icon.resolve())
    assert apps["Bar"]["icon_raster"] == str(icon.resolve())
    assert apps["Plain"]["icon"] == ""
    assert apps["Plain"]["icon_raster"] == ""
    assert apps["Svg"]["icon"] == str(svg.resolve())
    assert apps["Svg"]["icon_raster"] == ""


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
    assert apps[0]["icon_raster"] == ""


def test_dotted_theme_icon_names_resolve(tmp_path, monkeypatch):
    """org.xfce.thunar must not be truncated to org.xfce by Path.stem."""
    root = tmp_path / "rootfs"
    _desktop(
        root / "usr/share/applications",
        "thunar.desktop",
        "[Desktop Entry]\nType=Application\nName=Thunar\nExec=thunar %U\nIcon=org.xfce.thunar\n",
    )
    icon = root / "usr/share/icons/hicolor/48x48/apps/org.xfce.thunar.png"
    icon.parent.mkdir(parents=True)
    icon.write_bytes(b"png")
    monkeypatch.setattr(_queries, "container_rootfs", lambda _container: root)
    _queries.clear_icon_index()

    apps = _queries.guest_desktop_apps("debian")

    assert apps[0]["icon"] == str(icon.resolve())
    assert apps[0]["icon_raster"] == str(icon.resolve())


def test_empty_icon_index_is_not_cached(tmp_path, monkeypatch):
    root = tmp_path / "rootfs"
    _desktop(
        root / "usr/share/applications",
        "foo.desktop",
        "[Desktop Entry]\nType=Application\nName=Foo\nExec=foo\nIcon=foo\n",
    )
    monkeypatch.setattr(_queries, "container_rootfs", lambda _container: root)
    _queries.clear_icon_index()

    assert _queries.guest_desktop_apps("debian")[0]["icon"] == ""
    assert _queries.guest_desktop_apps("debian")[0]["icon_raster"] == ""
    icon = root / "usr/share/icons/hicolor/48x48/apps/foo.png"
    icon.parent.mkdir(parents=True)
    icon.write_bytes(b"png")

    assert _queries.guest_desktop_apps("debian")[0]["icon"] == str(icon.resolve())
    assert _queries.guest_desktop_apps("debian")[0]["icon_raster"] == str(icon.resolve())


def test_icon_index_cache_uses_a_tuple_key(tmp_path):
    root = tmp_path / "rootfs"
    icon = root / "usr/share/icons/hicolor/48x48/apps/foo.png"
    icon.parent.mkdir(parents=True)
    icon.write_bytes(b"png")
    _queries.clear_icon_index()

    index = _queries._icon_index(root)
    raster = _queries._icon_raster_index(root)

    assert "foo" in index
    assert "foo" in raster
    assert all(isinstance(key, tuple) for key in _queries._ICON_INDEX_CACHE)
    assert all(isinstance(key, tuple) for key in _queries._ICON_RASTER_CACHE)
    _queries.clear_icon_index()
    assert _queries._ICON_INDEX_CACHE == {}
    assert _queries._ICON_RASTER_CACHE == {}

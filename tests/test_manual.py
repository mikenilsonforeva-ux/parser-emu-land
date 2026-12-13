import os

import pytest

from app.core.catalog import Catalog, move_download
from app.core.errors import SiteError
from app.platforms import GenesisPlatform, PSXPlatform

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from app.gui.manual_window import ManualWindow  # noqa: E402


def page(tmp_path, key, game_id="1", name="Игра", encoding="utf-8"):
    """Синтетическая страница под селекторы парсеров, не копия сайта."""
    path = tmp_path / f"{key}{game_id}.html"
    path.write_bytes(
        f'<html><head><meta charset="{encoding}"></head><body>'
        f'<div class="fcontainer"><h4 class="rheader">{name}</h4>'
        f'<img id="pict_{game_id}">'
        f'<a class="btn-more" href="/consoles/{key}/x?id={game_id}">x</a>'
        "</div></body></html>".encode(encoding)
    )
    return path


@pytest.mark.parametrize("platform", [PSXPlatform(), GenesisPlatform()])
def test_import_merges_pages_without_duplicates(tmp_path, platform):
    catalog = Catalog(tmp_path / "c.db")
    first = page(tmp_path, platform.key, "1", "Бета", "windows-1251")
    for path in (first, first, page(tmp_path, platform.key, "2", "Альфа")):
        assert catalog.import_page(platform, path) == 1
    games = Catalog(tmp_path / "c.db").games(platform.key)
    assert [g["name"] for g in games] == ["Альфа", "Бета"]
    assert games[1]["url"].endswith(f"/consoles/{platform.key}/x?id=1")


def test_import_rejects_wrong_platform_and_empty_page(tmp_path):
    catalog = Catalog(tmp_path / "c.db")
    empty = tmp_path / "empty.html"
    empty.write_text("<html></html>")
    for path in (empty, page(tmp_path, "genesis")):
        with pytest.raises(SiteError):
            catalog.import_page(PSXPlatform(), path)
    assert catalog.games("psx") == []


def test_move_never_overwrites_and_keeps_bad_files(tmp_path):
    target = tmp_path / "psx"
    target.mkdir()
    (target / "a.7z").write_bytes(b"old")
    source = tmp_path / "a.7z"
    source.write_bytes(b"new")
    assert move_download(source, target) == target / "a_1.7z"
    assert (target / "a.7z").read_bytes() == b"old"
    for name, data in (("e.7z", b""), ("h.7z", b"<html>"), ("p.part", b"1")):
        (tmp_path / name).write_bytes(data)
        with pytest.raises(SiteError):
            move_download(tmp_path / name, target)
        assert (tmp_path / name).exists()


def test_window_imports_and_searches(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    window = ManualWindow(Catalog(tmp_path / "c.db"))
    reports = []
    monkeypatch.setattr(window, "report", lambda *a: reports.append(a))
    window.import_pages([page(tmp_path, "psx")])
    assert window.games_list.count() == 1
    window.search_edit.setText("нет такой")
    assert window.games_list.count() == 0
    assert "игр 1" in reports[0][1][0]
    window.deleteLater()
    app.processEvents()

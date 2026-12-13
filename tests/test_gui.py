import os
import threading
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from app.gui.main_window import MainWindow  # noqa: E402
from app.platforms import GenesisPlatform, PSXPlatform  # noqa: E402


def wait_until(condition):
    deadline = time.monotonic() + 5
    while not condition():
        assert time.monotonic() < deadline, "timeout"
        QApplication.processEvents()
        time.sleep(0.005)


@pytest.fixture
def gui(monkeypatch):
    """Окно с поддельными платформами; gate задерживает ответы."""
    app = QApplication.instance() or QApplication([])
    gate = threading.Event()
    gate.set()
    started = []
    errors = []

    def fake(value):
        def method(platform, *args):
            started.append(platform.key)
            assert gate.wait(5)
            return value(platform, *args)

        return method

    for cls in (PSXPlatform, GenesisPlatform):
        monkeypatch.setattr(cls, "get_games", fake(lambda p, *a: [
            {"id": "1", "name": f"{p.key} A"},
            {"id": "2", "name": f"{p.key} B"},
        ]))
        monkeypatch.setattr(cls, "get_files", fake(lambda p, game: [
            {"name": game["name"], "format": "-", "size": "-", "url": ""},
        ]))
    monkeypatch.setattr(
        QMessageBox, "critical", lambda *args: errors.append(args[2])
    )

    window = MainWindow()
    wait_until(lambda: not window.tasks.busy())
    yield window, gate, started, errors
    gate.set()
    window.tasks.cancel_all()
    wait_until(lambda: not window.tasks.busy())
    window.deleteLater()
    app.processEvents()


def test_last_selected_game_wins(gui):
    window, gate, started, errors = gui
    gate.clear()
    window.games_list.setCurrentRow(0)
    window.games_list.setCurrentRow(1)
    gate.set()
    wait_until(lambda: not window.tasks.busy())
    assert window.selected_file["name"] == window.game_label.text() == "psx B"
    assert errors == []


def test_stale_catalog_is_dropped_after_platform_switch(gui):
    window, gate, started, errors = gui
    gate.clear()
    started.clear()
    window.load_catalog()
    wait_until(lambda: started == ["psx"])
    window.platform_combo.setCurrentIndex(1)
    gate.set()
    wait_until(lambda: not window.tasks.busy())
    assert [g["name"] for g in window.games] == ["genesis A", "genesis B"]


def test_search_does_not_request_files(gui):
    window, gate, started, errors = gui
    started.clear()
    window.search_edit.setText("b")
    window.search_edit.setText("")
    assert started == [] and not window.tasks.busy()


def test_close_waits_for_running_task(gui, monkeypatch):
    window, gate, started, errors = gui
    quits = []
    monkeypatch.setattr(QApplication, "quit", lambda: quits.append(True))
    window.show()
    gate.clear()
    window.load_catalog()
    assert window.close() is False
    assert window.isHidden() and quits == []
    gate.set()
    wait_until(lambda: quits == [True])
    assert window.games == [] and errors == []


def test_download_can_be_cancelled_and_runs_once(gui, monkeypatch):
    window, gate, started, errors = gui
    calls = []

    def download_file(platform, info, directory, progress, check_cancel):
        calls.append(info)
        while True:
            check_cancel()
            time.sleep(0.005)

    monkeypatch.setattr(PSXPlatform, "download_file", download_file)
    window.games_list.setCurrentRow(0)
    wait_until(lambda: window.selected_file)
    window.download_selected()
    window.download_selected()
    assert not window.download_button.isEnabled()
    wait_until(lambda: calls)
    window.tasks.cancel("download")
    wait_until(lambda: not window.tasks.busy())
    assert len(calls) == 1 and errors == []

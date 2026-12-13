"""Ручной режим: программа не обращается к сайту сама."""

import sqlite3
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.core.catalog import Catalog, move_download
from app.core.errors import SiteError
from app.gui.main_window import MainWindow
from app.gui.theme import STYLESHEET
from app.platforms import PLATFORMS


class ManualWindow(QMainWindow):
    def __init__(self, catalog=None):
        super().__init__()
        self.catalog = catalog or Catalog()
        self.downloads = MainWindow.default_download_directory()

        self.setWindowTitle("EmuLand Downloader — ручной режим")
        self.resize(900, 650)
        self.setStyleSheet(STYLESHEET)

        central = QWidget()
        layout = QVBoxLayout(central)

        header = QHBoxLayout()
        self.platform_combo = QComboBox()
        for cls in PLATFORMS.values():
            self.platform_combo.addItem(cls.name, cls)
        self.platform_combo.currentIndexChanged.connect(self.reload)
        header.addWidget(self.platform_combo, 1)
        header.addWidget(self.button("Открыть сайт", self.open_site))
        header.addWidget(
            self.button("Импортировать страницы…", self.choose_pages)
        )
        layout.addLayout(header)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Поиск игры...")
        self.search_edit.textChanged.connect(self.reload)
        layout.addWidget(self.search_edit)

        self.games_list = QListWidget()
        self.games_list.itemDoubleClicked.connect(self.open_game)
        layout.addWidget(self.games_list)

        self.count_label = QLabel()
        layout.addWidget(self.count_label)

        footer = QHBoxLayout()
        footer.addWidget(self.button("Открыть в браузере", self.open_game))
        footer.addStretch()
        footer.addWidget(
            self.button("Разложить скачанные файлы…", self.choose_downloads)
        )
        layout.addLayout(footer)

        self.setCentralWidget(central)
        self.reload()

    def button(self, text, handler):
        button = QPushButton(text)
        button.clicked.connect(lambda *_: handler())
        return button

    def platform(self):
        return self.platform_combo.currentData()()

    def site_url(self):
        platform = self.platform()
        return getattr(platform, "catalog_url", None) or platform.root_url

    def reload(self, *_):
        games = self.catalog.games(self.platform().key)
        query = self.search_edit.text().casefold()
        self.games_list.clear()

        for game in games:
            if query in game["name"].casefold():
                item = QListWidgetItem(game["name"])
                item.setData(Qt.ItemDataRole.UserRole, game)
                self.games_list.addItem(item)

        self.count_label.setText(
            f"Показано {self.games_list.count()} из {len(games)}"
            if games
            else "Каталог пуст. Откройте сайт, сохраните страницу "
            "каталога (Ctrl+S) и импортируйте её."
        )

    def open_url(self, url):
        QDesktopServices.openUrl(QUrl(url))

    def open_site(self):
        self.open_url(self.site_url())

    def open_game(self, *_):
        item = self.games_list.currentItem()
        if item:
            game = item.data(Qt.ItemDataRole.UserRole)
            self.open_url(game["url"] or self.site_url())

    def choose_pages(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Сохранённые страницы", str(self.downloads),
            "HTML (*.html *.htm)",
        )
        if paths:
            self.import_pages(paths)

    def import_pages(self, paths):
        platform = self.platform()
        lines = []
        for path in paths:
            try:
                count = self.catalog.import_page(platform, path)
                lines.append(f"{Path(path).name}: игр {count}")
            except (OSError, sqlite3.Error, SiteError) as exc:
                lines.append(f"{Path(path).name}: {exc}")
        self.reload()
        self.report("Импорт", lines)

    def choose_downloads(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "Скачанные файлы", str(self.downloads)
        )
        if paths:
            self.move_files(paths)

    def move_files(self, paths):
        directory = self.downloads / self.platform().key
        lines = []
        for path in paths:
            try:
                lines.append(f"→ {move_download(path, directory)}")
            except (OSError, SiteError) as exc:
                lines.append(f"{Path(path).name}: {exc}")
        self.report(self.platform().name, lines)

    def report(self, title, lines):
        QMessageBox.information(self, title, "\n".join(lines))

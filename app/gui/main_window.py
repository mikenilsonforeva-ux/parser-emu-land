from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QLineEdit,
    QListWidget, QListWidgetItem, QProgressBar,
    QFileDialog, QSplitter, QMessageBox, QGroupBox,
    QStatusBar,
)

from app.platforms import PSXPlatform, GenesisPlatform


class Worker(QThread):
    result = Signal(object)
    error = Signal(str)
    progress = Signal(int)

    def __init__(self, function):
        super().__init__()
        self.function = function

    def run(self):
        try:
            result = self.function(self.progress.emit)
            self.result.emit(result)
        except Exception as exc:
            self.error.emit(f"{type(exc).__name__}: {exc}")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("EmuLand Downloader")
        self.resize(1100, 720)
        self.setMinimumSize(800, 550)

        self.platform = None
        self.games = []
        self.selected_game = None
        self.selected_file = None
        self.worker = None
        self.download_directory = self.default_download_directory()

        self.build_ui()
        self.apply_theme()
        self.load_catalog()

    @staticmethod
    def default_download_directory():
        russian = Path.home() / "Загрузки"
        english = Path.home() / "Downloads"
        return russian if russian.exists() else english

    def build_ui(self):
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("EmuLand Downloader")
        title.setObjectName("appTitle")
        header.addWidget(title)
        header.addStretch()

        self.platform_combo = QComboBox()
        self.platform_combo.addItem("Sony PlayStation (PSX)", "PSX")
        self.platform_combo.addItem("Sega Mega Drive / Genesis", "Genesis")
        self.platform_combo.currentIndexChanged.connect(
            self.load_catalog
        )
        header.addWidget(QLabel("Платформа:"))
        header.addWidget(self.platform_combo)

        self.refresh_button = QPushButton("Обновить каталог")
        self.refresh_button.clicked.connect(self.load_catalog)
        header.addWidget(self.refresh_button)

        root.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        games_box = QGroupBox("Игры")
        games_layout = QVBoxLayout(games_box)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Поиск игры...")
        self.search_edit.textChanged.connect(self.filter_games)
        games_layout.addWidget(self.search_edit)

        self.games_list = QListWidget()
        self.games_list.currentItemChanged.connect(
            self.select_game
        )
        games_layout.addWidget(self.games_list)

        self.games_count = QLabel("Игры не загружены")
        games_layout.addWidget(self.games_count)

        files_box = QGroupBox("Доступные файлы")
        files_layout = QVBoxLayout(files_box)

        self.game_label = QLabel("Выберите игру")
        self.game_label.setWordWrap(True)
        files_layout.addWidget(self.game_label)

        self.files_list = QListWidget()
        self.files_list.currentItemChanged.connect(
            self.select_file
        )
        files_layout.addWidget(self.files_list)

        self.file_info = QLabel("Выберите файл для загрузки")
        self.file_info.setWordWrap(True)
        files_layout.addWidget(self.file_info)

        splitter.addWidget(games_box)
        splitter.addWidget(files_box)
        splitter.setSizes([520, 520])

        root.addWidget(splitter, 1)

        destination_layout = QHBoxLayout()
        destination_layout.addWidget(QLabel("Папка загрузки:"))

        self.destination_label = QLabel(str(self.download_directory))
        self.destination_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        destination_layout.addWidget(self.destination_label, 1)

        choose_button = QPushButton("Выбрать папку")
        choose_button.clicked.connect(self.choose_directory)
        destination_layout.addWidget(choose_button)

        root.addLayout(destination_layout)

        bottom = QHBoxLayout()

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        bottom.addWidget(self.progress, 1)

        self.download_button = QPushButton("Скачать выбранный файл")
        self.download_button.setEnabled(False)
        self.download_button.clicked.connect(self.download_selected)
        bottom.addWidget(self.download_button)

        root.addLayout(bottom)

        self.setCentralWidget(central)
        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Готово")

    def apply_theme(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background: #17191e;
                color: #e6e8ed;
                font-size: 13px;
            }
            QLabel#appTitle {
                font-size: 23px;
                font-weight: 700;
                color: #ffffff;
            }
            QGroupBox {
                border: 1px solid #353943;
                border-radius: 8px;
                margin-top: 12px;
                padding: 10px;
                font-weight: 600;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QListWidget, QLineEdit, QComboBox {
                background: #22252c;
                border: 1px solid #3a3f4b;
                border-radius: 5px;
                padding: 7px;
                selection-background-color: #345b91;
            }
            QListWidget::item {
                padding: 7px;
                border-bottom: 1px solid #30343d;
            }
            QPushButton {
                background: #303b4d;
                border: 1px solid #46546b;
                border-radius: 5px;
                padding: 8px 13px;
            }
            QPushButton:hover {
                background: #3d506b;
            }
            QPushButton:disabled {
                color: #777d88;
                background: #252830;
            }
            QProgressBar {
                background: #252830;
                border: 1px solid #3a3f4b;
                border-radius: 5px;
                text-align: center;
                min-height: 20px;
            }
            QProgressBar::chunk {
                background: #3978bd;
                border-radius: 4px;
            }
        """)

    def current_platform(self):
        key = self.platform_combo.currentData()
        return PSXPlatform() if key == "PSX" else GenesisPlatform()

    def run_worker(self, function, on_success):
        if self.worker and self.worker.isRunning():
            QMessageBox.information(
                self, "Операция выполняется",
                "Дождитесь завершения текущей операции."
            )
            return

        self.worker = Worker(function)
        self.worker.result.connect(on_success)
        self.worker.error.connect(self.show_error)
        self.worker.progress.connect(self.progress.setValue)
        self.worker.finished.connect(self.worker_finished)
        self.worker.start()

    def worker_finished(self):
        self.worker = None

    def load_catalog(self, *_):
        self.platform = self.current_platform()
        self.games = []
        self.games_list.clear()
        self.files_list.clear()
        self.selected_game = None
        self.selected_file = None
        self.download_button.setEnabled(False)
        self.progress.setValue(0)

        self.refresh_button.setEnabled(False)
        self.statusBar().showMessage(
            f"Получение каталога: {self.platform.name}..."
        )

        self.run_worker(
            lambda progress: self.platform.get_games(),
            self.catalog_loaded,
        )

    def catalog_loaded(self, games):
        self.games = games
        self.refresh_button.setEnabled(True)
        self.filter_games()
        self.games_count.setText(f"Найдено игр: {len(games)}")
        self.statusBar().showMessage(
            f"Каталог загружен: {len(games)} игр"
        )

    def filter_games(self, *_):
        query = self.search_edit.text().casefold()
        self.games_list.clear()

        for game in self.games:
            if query not in game["name"].casefold():
                continue

            item = QListWidgetItem(game["name"])
            item.setData(Qt.ItemDataRole.UserRole, game)
            self.games_list.addItem(item)

    def select_game(self, current, previous=None):
        if current is None:
            return

        game = current.data(Qt.ItemDataRole.UserRole)
        self.selected_game = game
        self.selected_file = None
        self.files_list.clear()
        self.download_button.setEnabled(False)

        self.game_label.setText(game["name"])
        self.file_info.setText("Получение списка файлов...")
        self.statusBar().showMessage(
            f"Получение файлов: {game['name']}..."
        )

        platform = self.platform

        self.run_worker(
            lambda progress: platform.get_files(game),
            self.files_loaded,
        )

    def files_loaded(self, files):
        self.files_list.clear()

        for file_info in files:
            text = (
                f"{file_info['name']}   "
                f"({file_info['format']}, {file_info['size']})"
            )
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, file_info)
            self.files_list.addItem(item)

        self.file_info.setText(
            f"Доступно файлов: {len(files)}"
        )
        self.statusBar().showMessage(
            f"Найдено файлов: {len(files)}"
        )

        if files:
            self.files_list.setCurrentRow(0)

    def select_file(self, current, previous=None):
        if current is None:
            self.selected_file = None
            self.download_button.setEnabled(False)
            return

        self.selected_file = current.data(Qt.ItemDataRole.UserRole)
        self.download_button.setEnabled(True)
        self.file_info.setText(
            f"Файл: {self.selected_file['name']}\n"
            f"Формат: {self.selected_file['format']}\n"
            f"Размер: {self.selected_file['size']}"
        )

    def choose_directory(self):
        directory = QFileDialog.getExistingDirectory(
            self, "Папка для загрузки",
            str(self.download_directory),
        )

        if directory:
            self.download_directory = Path(directory)
            self.destination_label.setText(directory)

    def download_selected(self):
        if not self.selected_file or not self.platform:
            return

        file_info = self.selected_file
        directory = self.download_directory / self.platform.key
        platform = self.platform

        self.download_button.setEnabled(False)
        self.refresh_button.setEnabled(False)
        self.progress.setValue(0)
        self.statusBar().showMessage(
            f"Загрузка: {file_info['name']}"
        )

        self.run_worker(
            lambda progress: platform.download_file(
                file_info, directory, progress
            ),
            self.download_finished,
        )

    def download_finished(self, path):
        self.download_button.setEnabled(
            self.selected_file is not None
        )
        self.refresh_button.setEnabled(True)
        self.progress.setValue(100)
        self.statusBar().showMessage(
            f"Загрузка завершена: {path}"
        )

        QMessageBox.information(
            self, "Загрузка завершена",
            f"Файл сохранён:\n{path}"
        )

    def show_error(self, message):
        self.refresh_button.setEnabled(True)
        self.download_button.setEnabled(
            self.selected_file is not None
        )
        self.statusBar().showMessage("Ошибка операции")
        QMessageBox.critical(self, "Ошибка", message)

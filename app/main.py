import sys

from PySide6.QtWidgets import QApplication

from app.gui.main_window import MainWindow
from app.gui.manual_window import ManualWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("EmuLand Downloader")

    # Сетевой режим блокируется сайтом, поэтому по умолчанию ручной.
    window = MainWindow() if "--online" in sys.argv else ManualWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

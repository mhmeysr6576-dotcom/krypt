import sys

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFont

from krypt.ui import theme
from krypt.ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("KRYPT v6")
    app.setStyle("Fusion")
    app.setStyleSheet(theme.STYLE)
    font = QFont("Segoe UI", 10)
    app.setFont(font)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

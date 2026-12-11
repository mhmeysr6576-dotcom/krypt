STYLE = """
* {
    font-family: 'Segoe UI', 'Segoe UI Variable', Arial, sans-serif;
    outline: none;
}
QMainWindow, QDialog {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #0d1022, stop:1 #131832);
}
QWidget#sidebar {
    background: #0a0d1c;
    border-right: 1px solid #232a4d;
}
QLabel#appTitle {
    color: #ffffff;
    font-size: 21px;
    font-weight: 800;
    letter-spacing: 2px;
}
QLabel#appSubtitle {
    color: #6b74a8;
    font-size: 11px;
}
QPushButton.nav {
    text-align: left;
    padding: 11px 16px;
    border: none;
    border-radius: 10px;
    color: #9aa3cf;
    font-size: 13px;
    font-weight: 600;
    background: transparent;
}
QPushButton.nav:hover {
    background: #171d3a;
    color: #dfe3ff;
}
QPushButton.nav:checked {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #6d5cff, stop:1 #4a3ddb);
    color: #ffffff;
}
QWidget#hero {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #241a5e, stop:0.55 #3a2a8f, stop:1 #1b2352);
    border-radius: 18px;
    border: 1px solid #3d3480;
}
QLabel#heroTitle {
    color: #ffffff;
    font-size: 30px;
    font-weight: 800;
}
QLabel#heroText {
    color: #c7cdf5;
    font-size: 13px;
}
QLabel#pageHeader {
    color: #ffffff;
    font-size: 19px;
    font-weight: 700;
}
QLabel#sectionHeader {
    color: #aab2e0;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 1px;
}
QLabel#muted {
    color: #8a93c4;
    font-size: 12px;
}
QFrame.card {
    background: #141936;
    border: 1px solid #242c55;
    border-radius: 14px;
}
QLabel.cardTitle {
    color: #ffffff;
    font-size: 13px;
    font-weight: 700;
}
QLabel.cardText {
    color: #8a93c4;
    font-size: 11px;
}
QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QComboBox, QDateEdit, QTimeEdit {
    background: #0f1430;
    border: 1px solid #262e5c;
    border-radius: 9px;
    padding: 8px 10px;
    color: #e8ebff;
    font-size: 12px;
    selection-background-color: #6d5cff;
}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QDateEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 1px solid #6d5cff;
}
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView {
    background: #141936;
    color: #e8ebff;
    border: 1px solid #262e5c;
    selection-background-color: #6d5cff;
}
QPushButton {
    background: #1a2148;
    color: #dfe3ff;
    border: 1px solid #2c3565;
    border-radius: 9px;
    padding: 9px 18px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton:hover {
    background: #222a58;
    border-color: #3d487f;
}
QPushButton:disabled { color: #565e8f; background: #121735; }
QPushButton.primary {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #6d5cff, stop:1 #4a3ddb);
    color: #ffffff;
    border: none;
    font-weight: 700;
    padding: 10px 22px;
}
QPushButton.primary:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #7d6dff, stop:1 #5a4beb);
}
QPushButton.danger {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #e0455e, stop:1 #b32b47);
    color: #ffffff;
    border: none;
    font-weight: 700;
}
QPushButton.ghost {
    background: transparent;
    border: 1px solid #2c3565;
    color: #9aa3cf;
}
QTabWidget::pane {
    border: 1px solid #242c55;
    border-radius: 12px;
    background: #121735;
    top: -1px;
}
QTabBar::tab {
    background: transparent;
    color: #8a93c4;
    padding: 8px 14px;
    margin-right: 3px;
    border-top-left-radius: 9px;
    border-top-right-radius: 9px;
    font-size: 12px;
    font-weight: 600;
}
QTabBar::tab:selected {
    background: #1c2450;
    color: #ffffff;
}
QTabBar::tab:hover { color: #c9cfee; }
QCheckBox, QRadioButton {
    color: #c3c9ee;
    font-size: 12px;
    spacing: 8px;
}
QCheckBox::indicator, QRadioButton::indicator {
    width: 16px; height: 16px;
    border: 1px solid #354070;
    background: #0f1430;
    border-radius: 5px;
}
QCheckBox::indicator:checked, QRadioButton::indicator:checked {
    background: #6d5cff;
    border-color: #6d5cff;
}
QRadioButton::indicator { border-radius: 8px; }
QScrollBar:vertical {
    background: transparent; width: 9px; margin: 0;
}
QScrollBar::handle:vertical {
    background: #2a3160; border-radius: 4px; min-height: 30px;
}
QScrollBar::handle:vertical:hover { background: #3a4380; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar:horizontal { background: transparent; height: 9px; }
QScrollBar::handle:horizontal { background: #2a3160; border-radius: 4px; }
QProgressBar {
    background: #0f1430;
    border: 1px solid #262e5c;
    border-radius: 8px;
    text-align: center;
    color: #e8ebff;
    font-size: 11px;
}
QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #6d5cff, stop:1 #9a6cff);
    border-radius: 7px;
}
QListWidget {
    background: #0f1430;
    border: 1px solid #262e5c;
    border-radius: 10px;
    color: #e8ebff;
    padding: 4px;
}
QListWidget::item { padding: 8px; border-radius: 7px; }
QListWidget::item:selected { background: #6d5cff; color: white; }
QTableWidget {
    background: #0f1430;
    border: 1px solid #262e5c;
    border-radius: 10px;
    color: #e8ebff;
    gridline-color: #1d2447;
}
QHeaderView::section {
    background: #141936;
    color: #9aa3cf;
    border: none;
    padding: 8px;
    font-weight: 700;
}
QToolTip {
    background: #1c2450; color: #ffffff; border: 1px solid #3d487f;
    padding: 6px; border-radius: 6px;
}
QLabel#chip {
    background: #1c2450;
    border: 1px solid #34407a;
    border-radius: 10px;
    padding: 4px 10px;
    color: #aab2e0;
    font-size: 11px;
    font-weight: 600;
}
QLabel#chipOk {
    background: #10331f;
    border: 1px solid #1f5c35;
    border-radius: 10px;
    padding: 4px 10px;
    color: #6fe89a;
    font-size: 11px;
    font-weight: 600;
}
QLabel#chipWarn {
    background: #3a1e10;
    border: 1px solid #7a3d1f;
    border-radius: 10px;
    padding: 4px 10px;
    color: #ffb36f;
    font-size: 11px;
    font-weight: 600;
}
"""

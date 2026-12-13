STYLESHEET = """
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
"""

"""Estilos de la interfaz."""

APP_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #12161c;
    color: #e8edf5;
    font-family: "Segoe UI", "Cascadia Text", sans-serif;
    font-size: 13px;
}
QLabel#titleLabel {
    font-size: 20px;
    font-weight: 600;
    color: #f3f6fb;
    padding: 4px 0 8px 0;
}
QLabel#sectionLabel {
    font-size: 12px;
    font-weight: 600;
    color: #9aa7b8;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}
QListWidget, QTextEdit, QLineEdit, QSpinBox, QComboBox {
    background-color: #1a212b;
    border: 1px solid #2b3544;
    border-radius: 8px;
    padding: 6px;
    selection-background-color: #2f6fed;
}
QListWidget::item {
    padding: 8px;
    border-radius: 6px;
}
QListWidget::item:selected {
    background-color: #2f6fed;
}
QPushButton {
    background-color: #243041;
    border: 1px solid #334457;
    border-radius: 8px;
    padding: 8px 12px;
    min-height: 18px;
}
QPushButton:hover {
    background-color: #2d3b50;
}
QPushButton:pressed {
    background-color: #1d2836;
}
QPushButton#primaryButton {
    background-color: #2f6fed;
    border-color: #2f6fed;
    font-weight: 600;
}
QPushButton#primaryButton:hover {
    background-color: #4580f7;
}
QPushButton#dangerButton {
    background-color: #8b2e2e;
    border-color: #a33a3a;
}
QPushButton#successButton {
    background-color: #2f8f5b;
    border-color: #2f8f5b;
    font-weight: 600;
}
QPushButton#successButton:hover {
    background-color: #3aa56b;
}
QTabWidget::pane {
    border: 1px solid #2b3544;
    border-radius: 10px;
    top: -1px;
    background: #161c24;
}
QTabBar::tab {
    background: #1a212b;
    border: 1px solid #2b3544;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 8px 14px;
    margin-right: 4px;
}
QTabBar::tab:selected {
    background: #243041;
    color: #ffffff;
}
QStatusBar {
    background: #0e1217;
    color: #9aa7b8;
}
QGroupBox {
    border: 1px solid #2b3544;
    border-radius: 10px;
    margin-top: 12px;
    padding-top: 10px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
    color: #9aa7b8;
}
"""

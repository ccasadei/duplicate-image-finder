"""
UI Stylesheet & Theme Module

Author: Cristiano Casadei
Description: Provides modern dark theme Qt Style Sheet (QSS) definitions for PySide6 UI widgets.
"""

DARK_THEME_QSS = """
QMainWindow {
    background-color: #1e1e24;
    color: #e0e0e0;
}

QWidget {
    background-color: #1e1e24;
    color: #e0e0e0;
    font-family: 'Segoe UI', 'SF Pro Text', Helvetica, Arial, sans-serif;
    font-size: 13px;
}

QGroupBox {
    border: 1px solid #3a3a46;
    border-radius: 8px;
    margin-top: 12px;
    padding-top: 12px;
    font-weight: bold;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
    color: #4da6ff;
}

QLineEdit, QSpinBox, QDoubleSpinBox {
    background-color: #2a2a35;
    border: 1px solid #444456;
    border-radius: 6px;
    padding: 6px 10px;
    color: #ffffff;
}

QLineEdit:focus, QSpinBox:focus {
    border: 1px solid #4da6ff;
}

QPushButton {
    background-color: #3b3b4f;
    border: 1px solid #52526e;
    border-radius: 6px;
    padding: 8px 16px;
    color: #ffffff;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #4a4a66;
}

QPushButton:pressed {
    background-color: #2d2d3f;
}

QPushButton#btn_delete_a, QPushButton#btn_delete_b {
    background-color: #a83232;
    border: 1px solid #c94444;
}

QPushButton#btn_delete_a:hover, QPushButton#btn_delete_b:hover {
    background-color: #c94444;
}

QPushButton#btn_skip {
    background-color: #2b5c8f;
    border: 1px solid #3a7bc0;
}

QPushButton#btn_skip:hover {
    background-color: #3a7bc0;
}

QPushButton#btn_auto_dedup {
    background-color: #7b2cbf;
    border: 1px solid #9d4edd;
    color: #ffffff;
    font-weight: bold;
}

QPushButton#btn_auto_dedup:hover {
    background-color: #9d4edd;
}

QPushButton#btn_auto_dedup:disabled {
    background-color: #2a2a35;
    border: 1px solid #3a3a46;
    color: #666677;
}

QProgressBar {
    border: 1px solid #3a3a46;
    border-radius: 6px;
    text-align: center;
    background-color: #2a2a35;
    color: #ffffff;
}

QProgressBar::chunk {
    background-color: #4da6ff;
    border-radius: 5px;
}

QListWidget {
    background-color: #252530;
    border: 1px solid #3a3a46;
    border-radius: 8px;
    padding: 4px;
}

QListWidget::item {
    border-bottom: 1px solid #2f2f3d;
    padding: 10px;
    border-radius: 6px;
}

QListWidget::item:selected {
    background-color: #3a4866;
    color: #ffffff;
}

QLabel#lbl_meta {
    color: #b0b0c0;
    font-size: 12px;
}
"""

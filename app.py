"""
Application Launcher Entry Point

Author: Cristiano Casadei
Description: Initializes QApplication with system/custom application icon,
             window manager metadata, and displays the main window for Duplicate Image Finder.
"""

import sys
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow
from ui.icon_utils import get_app_icon, ensure_linux_desktop_entry


def main():
    """Application entry point."""
    ensure_linux_desktop_entry()

    app = QApplication(sys.argv)

    # Set application metadata for OS window managers and taskbar grouping
    app.setApplicationName("Duplicate Image Finder")
    app.setOrganizationName("Cristiano Casadei")
    app.setDesktopFileName("duplicate-image-finder")

    # Set application-wide icon (system theme or fallback asset)
    app_icon = get_app_icon()
    if not app_icon.isNull():
        app.setWindowIcon(app_icon)

    window = MainWindow()
    if not app_icon.isNull():
        window.setWindowIcon(app_icon)

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

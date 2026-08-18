"""
Application Icon Utility Module

Author: Cristiano Casadei
Description: Provides system theme icon discovery with fallback to custom embedded asset PNG icons,
             and handles Linux GNOME/Ubuntu desktop launcher registration for dock icon display.
"""

import os
import sys
import shutil
from PySide6.QtGui import QIcon


def ensure_linux_desktop_entry():
    """
    On Linux (Ubuntu/GNOME/KDE), registers a .desktop entry and installs the app icon
    to ~/.local/share/icons/ and ~/.local/share/applications/ so GNOME Dock / Taskbar
    properly displays the application icon for StartupWMClass='duplicate-image-finder'.
    """
    if not sys.platform.startswith("linux"):
        return

    try:
        home = os.path.expanduser("~")
        project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        icon_source = os.path.join(project_dir, "assets", "app_icon.png")

        # 1. Copy icon to standard hicolor icons directory for theme lookup
        icon_target_dir = os.path.join(home, ".local", "share", "icons", "hicolor", "256x256", "apps")
        os.makedirs(icon_target_dir, exist_ok=True)
        icon_target_path = os.path.join(icon_target_dir, "duplicate-image-finder.png")

        if os.path.exists(icon_source):
            shutil.copy2(icon_source, icon_target_path)

        # Also copy to pixmaps fallback
        pixmaps_dir = os.path.join(home, ".local", "share", "pixmaps")
        os.makedirs(pixmaps_dir, exist_ok=True)
        shutil.copy2(icon_source, os.path.join(pixmaps_dir, "duplicate-image-finder.png"))

        # 2. Create .desktop launcher in ~/.local/share/applications/
        apps_dir = os.path.join(home, ".local", "share", "applications")
        os.makedirs(apps_dir, exist_ok=True)
        desktop_file_path = os.path.join(apps_dir, "duplicate-image-finder.desktop")

        uv_path = shutil.which("uv") or "uv"
        exec_cmd = f"{uv_path} run --directory \"{project_dir}\" app.py"

        desktop_content = f"""[Desktop Entry]
Type=Application
Name=Duplicate Image Finder
Comment=Find duplicate and similar images by content
Exec={exec_cmd}
Icon=duplicate-image-finder
Terminal=false
Categories=Utility;Graphics;
StartupWMClass=duplicate-image-finder
X-GNOME-SingleWindow=true
"""
        with open(desktop_file_path, "w", encoding="utf-8") as f:
            f.write(desktop_content)

    except Exception:
        pass


def get_app_icon() -> QIcon:
    """
    Retrieves the application icon, preferring custom icon or system theme icons.

    :return: A populated QIcon instance.
    """
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    icon_path = os.path.join(base_dir, "assets", "app_icon.png")

    if os.path.exists(icon_path):
        icon = QIcon(icon_path)
        if not icon.isNull():
            return icon

    system_icon_names = [
        "duplicate-image-finder",
        "image-similar",
        "folder-image",
        "multimedia-photo-viewer",
        "image-x-generic",
        "edit-find",
        "system-search",
        "search"
    ]

    for icon_name in system_icon_names:
        if QIcon.hasThemeIcon(icon_name):
            icon = QIcon.fromTheme(icon_name)
            if not icon.isNull():
                return icon

    return QIcon()

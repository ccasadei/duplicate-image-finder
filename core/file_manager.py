"""
File Manager & Image Metadata Module

Author: Cristiano Casadei
Description: Provides image file metadata extraction and safe trash/permanent file deletion utilities.
"""

import os
import datetime
from typing import Dict, Any, Tuple
from PIL import Image
import send2trash

# Supported image file extensions for duplicate scanning
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff", ".gif"}
SUPPORTED_EXTENSIONS_TUPLE = (".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tiff", ".gif")


def get_image_metadata(file_path: str) -> Dict[str, Any]:
    """
    Extracts image metadata including resolution, formatted file size, and modification date.

    :param file_path: Path to the target image file.
    :return: Dictionary containing metadata fields.
    """
    if not os.path.exists(file_path):
        return {
            "file_path": file_path,
            "filename": os.path.basename(file_path),
            "width": 0,
            "height": 0,
            "dimensions": "0 x 0 px",
            "size_bytes": 0,
            "file_size_str": "0 B",
            "modified_str": "-",
            "exists": False
        }

    # Retrieve file size and format human-readable string
    size_bytes = os.path.getsize(file_path)
    if size_bytes < 1024:
        size_str = f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        size_str = f"{size_bytes / 1024:.1f} KB"
    else:
        size_str = f"{size_bytes / (1024 * 1024):.2f} MB"

    # Retrieve file modification timestamp
    mtime = os.path.getmtime(file_path)
    mtime_str = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")

    # Read image dimensions efficiently via Pillow header
    w, h = 0, 0
    try:
        with Image.open(file_path) as img:
            w, h = img.size
    except Exception:
        pass

    return {
        "file_path": file_path,
        "filename": os.path.basename(file_path),
        "width": w,
        "height": h,
        "dimensions": f"{w} x {h} px",
        "size_bytes": size_bytes,
        "file_size_str": size_str,
        "modified_str": mtime_str,
        "exists": True
    }


def delete_file(file_path: str, use_trash: bool = True) -> Tuple[bool, str]:
    """
    Safely deletes a file by sending it to the OS trash or removing it permanently.

    :param file_path: Path to the file to delete.
    :param use_trash: If True, moves file to OS Recycle Bin/Trash.
    :return: Tuple (success: bool, message: str).
    """
    if not os.path.exists(file_path):
        return False, "File does not exist."

    try:
        if use_trash:
            send2trash.send2trash(file_path)
            return True, "Moved to Trash"
        else:
            os.remove(file_path)
            return True, "Permanently deleted"
    except Exception as e:
        # Fallback to direct file removal if trash mechanism fails
        try:
            os.remove(file_path)
            return True, "Permanently deleted (trash fallback)"
        except Exception as ex:
            return False, f"Deletion error: {str(ex)}"

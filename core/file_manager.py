"""
File Manager & Image Metadata Module

Author: Cristiano Casadei
Description: Provides image file metadata extraction and safe trash/permanent file deletion utilities.
"""

import os
import datetime
from typing import Dict, Any, Tuple, Optional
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


def normalize_pair_order(
    file_a: str, 
    file_b: str, 
    meta_a: Optional[Dict[str, Any]] = None, 
    meta_b: Optional[Dict[str, Any]] = None
) -> Tuple[str, str, Dict[str, Any], Dict[str, Any], bool]:
    """
    Compares two image files and returns them ordered such that the unfavorable
    (lower resolution, smaller file size, or in case of tie, file_a) is ALWAYS the first element (file_a).

    :param file_a: First image file path.
    :param file_b: Second image file path.
    :param meta_a: Optional pre-fetched metadata dictionary for file_a.
    :param meta_b: Optional pre-fetched metadata dictionary for file_b.
    :return: Tuple of (unfavorable_file, favorable_file, meta_unfavorable, meta_favorable, is_strictly_lower)
    """
    meta_info_a = meta_a or get_image_metadata(file_a)
    meta_info_b = meta_b or get_image_metadata(file_b)

    pixels_a = meta_info_a["width"] * meta_info_a["height"]
    pixels_b = meta_info_b["width"] * meta_info_b["height"]
    size_a = meta_info_a["size_bytes"]
    size_b = meta_info_b["size_bytes"]

    is_b_lower = (pixels_b < pixels_a) or (pixels_a == pixels_b and size_b < size_a)
    is_a_lower = (pixels_a < pixels_b) or (pixels_a == pixels_b and size_a < size_b)

    if is_b_lower:
        return file_b, file_a, meta_info_b, meta_info_a, True
    elif is_a_lower:
        return file_a, file_b, meta_info_a, meta_info_b, True
    else:
        # Tied in resolution and size -> file_a is designated unfavorable by default
        return file_a, file_b, meta_info_a, meta_info_b, False


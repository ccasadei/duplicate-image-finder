"""
Side-by-Side Image Comparison Widget

Author: Cristiano Casadei
Description: Custom PySide6 widget providing aspect-ratio preserving equal-size visual
             comparison of matched image pairs with resolution/file metadata, automatic
             lower-quality deletion candidate normalization to Left (Image A), and delete controls.
"""

import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, 
    QGroupBox, QSizePolicy
)
from PySide6.QtGui import QPixmap, QImageReader, QImage
from PySide6.QtCore import Qt, Signal
from core.file_manager import get_image_metadata


class AspectImageLabel(QLabel):
    """
    Custom QLabel that automatically scales pixmaps while maintaining aspect ratio,
    ensuring images fit cleanly inside equal display bounding boxes.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(200, 200)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet("background-color: #121218; border-radius: 6px; border: 1px solid #2a2a38;")
        self._pixmap = None

    def setImagePath(self, path: str, preloaded_image: Optional[QImage] = None):
        """
        Loads an image from preloaded QImage or file path using QImageReader
        with auto-transformation (EXIF orientation).
        """
        if preloaded_image and not preloaded_image.isNull():
            self._pixmap = QPixmap.fromImage(preloaded_image)
        elif path and os.path.exists(path):
            reader = QImageReader(path)
            reader.setAutoTransform(True)
            image = reader.read()
            if not image.isNull():
                self._pixmap = QPixmap.fromImage(image)
            else:
                self._pixmap = None
        else:
            self._pixmap = None

        self.update_display()

    def resizeEvent(self, event):
        """Re-scales display pixmap dynamically when window layout is resized."""
        super().resizeEvent(event)
        self.update_display()

    def update_display(self):
        """Smoothly scales internal pixmap to current widget dimensions maintaining aspect ratio."""
        if self._pixmap and not self._pixmap.isNull():
            scaled = self._pixmap.scaled(
                self.size(), 
                Qt.KeepAspectRatio, 
                Qt.SmoothTransformation
            )
            super().setPixmap(scaled)
        else:
            super().setText("No Image Loaded")


class SideBySideComparisonWidget(QWidget):
    """
    Main widget displaying two images side-by-side with resolution, file size,
    modification date, action buttons (Delete A, Delete B, Skip/Next), and
    automatic left-side (Image A) normalization for lower-quality deletion candidates.
    """

    # Signals for user actions
    delete_a_requested = Signal(str)
    delete_b_requested = Signal(str)
    skip_requested = Signal()

    NORMAL_BOX_STYLE = """
    QGroupBox {
        border: 1px solid #3a3a4c;
        border-radius: 8px;
        margin-top: 12px;
        padding: 10px;
        background-color: #181822;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        subcontrol-position: top left;
        padding: 2px 8px;
        color: #4da6ff;
        font-weight: bold;
    }
    """

    CANDIDATE_BOX_STYLE = """
    QGroupBox {
        border: 2px solid #e74c3c;
        border-radius: 8px;
        margin-top: 12px;
        padding: 10px;
        background-color: #331515;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        subcontrol-position: top left;
        padding: 2px 8px;
        color: #ff6b6b;
        font-weight: bold;
    }
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.file_a = ""
        self.file_b = ""
        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # Header similarity banner
        self.lbl_similarity_header = QLabel("Select an image pair to compare")
        self.lbl_similarity_header.setAlignment(Qt.AlignCenter)
        self.lbl_similarity_header.setStyleSheet("font-size: 16px; font-weight: bold; color: #4da6ff; padding: 6px;")
        main_layout.addWidget(self.lbl_similarity_header)

        # Images side-by-side container
        images_layout = QHBoxLayout()
        images_layout.setSpacing(15)

        # Container Image A
        self.box_a = QGroupBox("Image A")
        self.box_a.setStyleSheet(self.NORMAL_BOX_STYLE)
        layout_a = QVBoxLayout(self.box_a)
        self.img_label_a = AspectImageLabel()
        self.meta_a = QLabel("-")
        self.meta_a.setObjectName("lbl_meta")
        self.meta_a.setWordWrap(True)
        self.btn_del_a = QPushButton("🗑️ Delete Image A")
        self.btn_del_a.setObjectName("btn_delete_a")
        self.btn_del_a.clicked.connect(lambda: self.delete_a_requested.emit(self.file_a))

        layout_a.addWidget(self.img_label_a, stretch=1)
        layout_a.addWidget(self.meta_a)
        layout_a.addWidget(self.btn_del_a)

        # Container Image B
        self.box_b = QGroupBox("Image B")
        self.box_b.setStyleSheet(self.NORMAL_BOX_STYLE)
        layout_b = QVBoxLayout(self.box_b)
        self.img_label_b = AspectImageLabel()
        self.meta_b = QLabel("-")
        self.meta_b.setObjectName("lbl_meta")
        self.meta_b.setWordWrap(True)
        self.btn_del_b = QPushButton("🗑️ Delete Image B")
        self.btn_del_b.setObjectName("btn_delete_b")
        self.btn_del_b.clicked.connect(lambda: self.delete_b_requested.emit(self.file_b))

        layout_b.addWidget(self.img_label_b, stretch=1)
        layout_b.addWidget(self.meta_b)
        layout_b.addWidget(self.btn_del_b)

        images_layout.addWidget(self.box_a, stretch=1)
        images_layout.addWidget(self.box_b, stretch=1)

        main_layout.addLayout(images_layout, stretch=1)

        # Bottom skip/next bar
        bottom_layout = QHBoxLayout()
        bottom_layout.setAlignment(Qt.AlignCenter)
        self.btn_skip = QPushButton("⏩ Skip / Keep Both (Proceed to Next Pair)")
        self.btn_skip.setObjectName("btn_skip")
        self.btn_skip.setMinimumWidth(320)
        self.btn_skip.clicked.connect(lambda: self.skip_requested.emit())
        bottom_layout.addWidget(self.btn_skip)

        main_layout.addLayout(bottom_layout)

    def clear(self):
        """Clears all displayed images, metadata, and resets panel background styling."""
        self.file_a = ""
        self.file_b = ""
        self.lbl_similarity_header.setText("Select an image pair to compare")
        self.img_label_a.setImagePath("")
        self.img_label_b.setImagePath("")
        self.meta_a.setText("-")
        self.meta_b.setText("-")
        self.box_a.setTitle("Image A")
        self.box_b.setTitle("Image B")
        self.box_a.setStyleSheet(self.NORMAL_BOX_STYLE)
        self.box_b.setStyleSheet(self.NORMAL_BOX_STYLE)

    def set_pair(
        self, 
        file_a: str, 
        file_b: str, 
        similarity: float,
        preloaded_a: Optional[QImage] = None,
        preloaded_b: Optional[QImage] = None,
        meta_a: Optional[Dict[str, Any]] = None,
        meta_b: Optional[Dict[str, Any]] = None
    ):
        """
        Populates side-by-side view with image pair data, metadata, and automatically
        normalizes the lower quality/resolution candidate to Image A (Left side) with red background.
        """
        meta_info_a = meta_a or get_image_metadata(file_a)
        meta_info_b = meta_b or get_image_metadata(file_b)

        # Determine if Image B is lower quality than Image A (resolution first, then file size)
        pixels_a = meta_info_a["width"] * meta_info_a["height"]
        pixels_b = meta_info_b["width"] * meta_info_b["height"]
        size_a = meta_info_a["size_bytes"]
        size_b = meta_info_b["size_bytes"]

        is_b_lower = (pixels_b < pixels_a) or (pixels_a == pixels_b and size_b < size_a)
        is_a_lower = (pixels_a < pixels_b) or (pixels_a == pixels_b and size_a < size_b)

        # Always swap so that lower quality image is file_a (Left / Image A)
        if is_b_lower:
            file_a, file_b = file_b, file_a
            meta_info_a, meta_info_b = meta_info_b, meta_info_a
            preloaded_a, preloaded_b = preloaded_b, preloaded_a
            is_a_lower = True

        self.file_a = file_a
        self.file_b = file_b

        self.lbl_similarity_header.setText(f"Content Similarity: {similarity:.1f}%")

        self.img_label_a.setImagePath(file_a, preloaded_a)
        self.img_label_b.setImagePath(file_b, preloaded_b)

        # If Image A is lower quality, highlight left panel with red background
        if is_a_lower:
            self.box_a.setStyleSheet(self.CANDIDATE_BOX_STYLE)
            self.box_b.setStyleSheet(self.NORMAL_BOX_STYLE)
            self.box_a.setTitle("Image A ⚠️ [Suggested Deletion - Lower Quality]")
            self.box_b.setTitle("Image B")
        else:
            self.box_a.setStyleSheet(self.NORMAL_BOX_STYLE)
            self.box_b.setStyleSheet(self.NORMAL_BOX_STYLE)
            self.box_a.setTitle("Image A")
            self.box_b.setTitle("Image B")

        self.meta_a.setText(
            f"<b>Name:</b> {meta_info_a['filename']}<br>"
            f"<b>Dimensions:</b> {meta_info_a['dimensions']}<br>"
            f"<b>File Size:</b> {meta_info_a['file_size_str']}<br>"
            f"<b>Modified:</b> {meta_info_a['modified_str']}<br>"
            f"<b>Path:</b> <small>{file_a}</small>"
        )

        self.meta_b.setText(
            f"<b>Name:</b> {meta_info_b['filename']}<br>"
            f"<b>Dimensions:</b> {meta_info_b['dimensions']}<br>"
            f"<b>File Size:</b> {meta_info_b['file_size_str']}<br>"
            f"<b>Modified:</b> {meta_info_b['modified_str']}<br>"
            f"<b>Path:</b> <small>{file_b}</small>"
        )

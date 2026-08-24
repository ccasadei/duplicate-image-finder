"""
Main Window Module

Author: Cristiano Casadei
Description: Main PySide6 application window integrating folder controls, scanning options,
             live progress tracking, matched pairs navigation list, side-by-side comparison view,
             no-duplicates notifications, background prefetch caching, auto-confirm deletion,
             and batch auto-deduplication of unfavorable/lower-quality images.
"""

import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter, 
    QLabel, QLineEdit, QPushButton, QFileDialog, QSpinBox, 
    QProgressBar, QListWidget, QListWidgetItem, QMessageBox, QCheckBox,
    QApplication
)
from PySide6.QtCore import Qt
from ui.styles import DARK_THEME_QSS
from ui.comparison_widget import SideBySideComparisonWidget
from ui.icon_utils import get_app_icon
from core.scanner import ImageScannerThread
from core.file_manager import delete_file, normalize_pair_order
from core.cache_manager import ImageCacheManager


class MainWindow(QMainWindow):
    """
    Main Application Window for Duplicate Image Finder.
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Duplicate Image Finder - Content & Scale Invariant Search")
        self.resize(1280, 800)
        self.setStyleSheet(DARK_THEME_QSS)

        app_icon = get_app_icon()
        if not app_icon.isNull():
            self.setWindowIcon(app_icon)

        self.pairs_data = []
        self.current_pair_index = -1
        self.scanner_thread = None
        self.cache_manager = ImageCacheManager()

        self._init_ui()

    def _init_ui(self):
        """Initializes GUI widgets and layouts."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        root_layout = QVBoxLayout(central_widget)
        root_layout.setContentsMargins(15, 15, 15, 15)
        root_layout.setSpacing(12)

        # Top Control Toolbar Layout
        toolbar_layout = QHBoxLayout()
        toolbar_layout.setSpacing(10)

        lbl_dir = QLabel("Folder Path:")
        self.txt_dir = QLineEdit()
        self.txt_dir.setPlaceholderText("Select or paste folder path (local or remote/network share)...")

        btn_browse = QPushButton("📁 Browse...")
        btn_browse.clicked.connect(self._browse_directory)

        lbl_threshold = QLabel("Similarity Threshold:")
        self.spin_threshold = QSpinBox()
        self.spin_threshold.setRange(50, 100)
        self.spin_threshold.setValue(90)
        self.spin_threshold.setSuffix("%")

        self.chk_recursive = QCheckBox("Include Subfolders")
        self.chk_recursive.setChecked(True)

        self.chk_multithread = QCheckBox("Multi-Thread Scan")
        self.chk_multithread.setChecked(True)
        self.chk_multithread.setToolTip("Enable multi-core parallel processing. If unchecked, scans using a single thread.")

        self.chk_auto_confirm = QCheckBox("Auto-Confirm Deletion")
        self.chk_auto_confirm.setToolTip("Automatically confirm file deletion without showing confirmation dialogs")

        self.btn_scan = QPushButton("🔍 Start Scan")
        self.btn_scan.setStyleSheet("background-color: #2b8048; color: white; font-weight: bold;")
        self.btn_scan.clicked.connect(self._toggle_scan)

        self.btn_auto_dedup = QPushButton("⚡ Auto-Deduplicate All")
        self.btn_auto_dedup.setObjectName("btn_auto_dedup")
        self.btn_auto_dedup.setToolTip("Automatically delete the lower-quality/unfavorable version (Image A) for all detected duplicate pairs")
        self.btn_auto_dedup.setEnabled(False)
        self.btn_auto_dedup.clicked.connect(self._on_auto_deduplicate)

        toolbar_layout.addWidget(lbl_dir)
        toolbar_layout.addWidget(self.txt_dir, stretch=1)
        toolbar_layout.addWidget(btn_browse)
        toolbar_layout.addWidget(lbl_threshold)
        toolbar_layout.addWidget(self.spin_threshold)
        toolbar_layout.addWidget(self.chk_recursive)
        toolbar_layout.addWidget(self.chk_multithread)
        toolbar_layout.addWidget(self.chk_auto_confirm)
        toolbar_layout.addWidget(self.btn_scan)
        toolbar_layout.addWidget(self.btn_auto_dedup)

        root_layout.addLayout(toolbar_layout)

        # Progress Bar Layout
        progress_layout = QHBoxLayout()
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.lbl_status = QLabel("Ready.")
        self.lbl_status.setStyleSheet("color: #a0a0b0;")
        self.lbl_status.setMinimumWidth(200)
        self.lbl_status.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        progress_layout.addWidget(self.progress_bar, stretch=1)
        progress_layout.addWidget(self.lbl_status)

        root_layout.addLayout(progress_layout)

        # Main Splitter (Left: Pairs List Panel, Right: Side-by-Side Comparison Panel)
        splitter = QSplitter(Qt.Horizontal)

        # Left panel: List of matched pairs
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)

        self.lbl_list_header = QLabel("Matched Pairs Found (0)")
        self.lbl_list_header.setStyleSheet("font-weight: bold; font-size: 14px; color: #4da6ff;")

        self.list_pairs = QListWidget()
        self.list_pairs.currentRowChanged.connect(self._on_pair_selected)

        left_layout.addWidget(self.lbl_list_header)
        left_layout.addWidget(self.list_pairs)

        # Right panel: Side-by-Side viewer
        self.comparison_widget = SideBySideComparisonWidget()
        self.comparison_widget.delete_a_requested.connect(self._on_delete_image_a)
        self.comparison_widget.delete_b_requested.connect(self._on_delete_image_b)
        self.comparison_widget.skip_requested.connect(self._on_skip_pair)

        splitter.addWidget(left_widget)
        splitter.addWidget(self.comparison_widget)
        splitter.setSizes([350, 930])

        root_layout.addWidget(splitter, stretch=1)

    def _browse_directory(self):
        """Opens directory picker dialog."""
        folder = QFileDialog.getExistingDirectory(self, "Select Directory (Local or Remote)")
        if folder:
            self.txt_dir.setText(folder)

    def _toggle_scan(self):
        """Starts background scan or cancels running scan."""
        if self.scanner_thread and self.scanner_thread.isRunning():
            self.scanner_thread.cancel()
            self.lbl_status.setText("Cancelling scan...")
            return

        directory = self.txt_dir.text().strip()
        if not directory or not os.path.exists(directory):
            QMessageBox.warning(self, "Invalid Directory", "Please select a valid directory path to scan.")
            return

        self.pairs_data = []
        self.cache_manager.clear()
        self.list_pairs.clear()
        self.comparison_widget.clear()
        self.lbl_list_header.setText("Matched Pairs Found (0)")
        self.btn_auto_dedup.setEnabled(False)
        self.progress_bar.setValue(0)
        self.btn_scan.setText("🛑 Stop Scan")
        self.btn_scan.setStyleSheet("background-color: #a83232; color: white;")
        self.lbl_status.setText("Starting directory scan...")

        self.scanner_thread = ImageScannerThread(
            directory=directory,
            threshold_pct=float(self.spin_threshold.value()),
            recursive=self.chk_recursive.isChecked(),
            multithread=self.chk_multithread.isChecked()
        )
        self.scanner_thread.progress_updated.connect(self._on_scan_progress)
        self.scanner_thread.scan_finished.connect(self._on_scan_finished)
        self.scanner_thread.scan_error.connect(self._on_scan_error)
        self.scanner_thread.start()

    def _on_scan_progress(self, current: int, total: int, filename: str):
        """Callback for live scanning progress updates displaying percentage and file counts."""
        pct = int((current / max(1, total)) * 100)
        self.progress_bar.setValue(pct)
        self.lbl_status.setText(f"Processing: {current} / {total} files")

    def _on_scan_finished(self, pairs: list):
        """Callback executed when scanning completes."""
        self.btn_scan.setText("🔍 Start Scan")
        self.btn_scan.setStyleSheet("background-color: #2b8048; color: white;")
        self.progress_bar.setValue(100)

        # Normalize pairs so file_a is always the unfavorable/lower-quality version
        normalized_pairs = []
        for p in pairs:
            unfav, fav, _, _, _ = normalize_pair_order(p["file_a"], p["file_b"])
            normalized_pairs.append({
                "file_a": unfav,
                "file_b": fav,
                "similarity": p["similarity"]
            })

        self.pairs_data = normalized_pairs
        self.cache_manager.clear()
        self.lbl_list_header.setText(f"Matched Pairs Found ({len(normalized_pairs)})")

        if not normalized_pairs:
            self.btn_auto_dedup.setEnabled(False)
            self.lbl_status.setText("Scan complete. No duplicate image pairs found.")
            self.comparison_widget.clear()
            QMessageBox.information(
                self, 
                "Scan Complete", 
                "No duplicate image pairs were found matching the selected similarity threshold."
            )
        else:
            self.btn_auto_dedup.setEnabled(True)
            self.lbl_status.setText(f"Scan complete. Found {len(normalized_pairs)} matched duplicate pairs.")
            for idx, p in enumerate(normalized_pairs):
                fn_a = os.path.basename(p["file_a"])
                fn_b = os.path.basename(p["file_b"])
                item_text = f"#{idx+1} [{p['similarity']:.1f}% Similarity]\n• {fn_a}\n• {fn_b}"
                item = QListWidgetItem(item_text)
                self.list_pairs.addItem(item)

            # Start background prefetching for the first 5 pairs
            self.cache_manager.prefetch_upcoming_pairs(normalized_pairs, 0, window_size=20)
            self.list_pairs.setCurrentRow(0)

    def _on_scan_error(self, err_msg: str):
        """Callback executed if scan worker encounters an unhandled exception."""
        self.btn_scan.setText("🔍 Start Scan")
        self.btn_scan.setStyleSheet("background-color: #2b8048; color: white;")
        self.lbl_status.setText("Scan failed.")
        self.btn_auto_dedup.setEnabled(bool(self.pairs_data))
        QMessageBox.critical(self, "Scan Error", f"An error occurred during scanning:\n{err_msg}")

    def _on_pair_selected(self, row: int):
        """Callback when user selects a pair item from the list."""
        if 0 <= row < len(self.pairs_data):
            self.current_pair_index = row
            p = self.pairs_data[row]

            # Fetch pre-cached images and metadata if available in RAM
            qimg_a, meta_a = self.cache_manager.get_cached_item(p["file_a"])
            qimg_b, meta_b = self.cache_manager.get_cached_item(p["file_b"])

            self.comparison_widget.set_pair(
                p["file_a"], p["file_b"], p["similarity"],
                preloaded_a=qimg_a, preloaded_b=qimg_b,
                meta_a=meta_a, meta_b=meta_b
            )

            # Prefetch the next 5 pairs in background thread pool
            self.cache_manager.prefetch_upcoming_pairs(self.pairs_data, row, window_size=20)
        else:
            self.current_pair_index = -1
            self.comparison_widget.clear()

    def _on_delete_image_a(self, file_path: str):
        """Deletes Image A."""
        if file_path:
            self._handle_file_deletion(file_path)

    def _on_delete_image_b(self, file_path: str):
        """Deletes Image B."""
        if file_path:
            self._handle_file_deletion(file_path)

    def _handle_file_deletion(self, file_path: str):
        """
        Deletes the specified file with optional user confirmation
        based on the auto-confirm setting.
        """
        fn = os.path.basename(file_path)
        auto_confirm = self.chk_auto_confirm.isChecked()

        if not auto_confirm:
            reply = QMessageBox.question(
                self, 
                "Confirm Deletion", 
                f"Are you sure you want to delete the file:\n{fn}?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return

        success, msg = delete_file(file_path, use_trash=True)
        if success:
            if not auto_confirm:
                QMessageBox.information(self, "Deleted", f"Successfully deleted {fn} ({msg}).")

            # Remove all pairs referencing the deleted file
            self.pairs_data = [
                p for p in self.pairs_data 
                if p["file_a"] != file_path and p["file_b"] != file_path
            ]
            self._refresh_pairs_list()
        else:
            QMessageBox.critical(self, "Error", f"Could not delete file:\n{msg}")

    def _on_auto_deduplicate(self):
        """
        Batch-deletes the lower-quality/unfavorable version (Image A) of all discovered duplicate pairs
        with a real-time progress bar and status updates.
        """
        if not self.pairs_data:
            return

        total_pairs = len(self.pairs_data)
        auto_confirm = self.chk_auto_confirm.isChecked()

        if not auto_confirm:
            reply = QMessageBox.question(
                self,
                "Confirm Auto-Deduplication",
                f"Are you sure you want to automatically delete the lower-quality image (Image A) "
                f"for all {total_pairs} duplicate pairs?\n\n"
                "Deleted files will be safely moved to the OS Trash Bin.",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return

        # Disable interactive controls during batch deletion
        self.btn_auto_dedup.setEnabled(False)
        self.btn_scan.setEnabled(False)
        self.list_pairs.setEnabled(False)
        self.comparison_widget.setEnabled(False)

        deleted_files = set()
        deleted_count = 0
        failed_count = 0

        initial_pairs = list(self.pairs_data)
        self.progress_bar.setValue(0)
        self.lbl_status.setText(f"Deduplicating: 0 / {total_pairs} pairs...")

        for idx, p in enumerate(initial_pairs):
            fa = p["file_a"]
            fb = p["file_b"]

            # Normalize to ensure unfavorable candidate is identified
            unfav, _, _, _, _ = normalize_pair_order(fa, fb)

            # Check if this unfavorable file was already deleted in a previous overlapping pair
            if unfav in deleted_files or not os.path.exists(unfav):
                pass
            else:
                success, _ = delete_file(unfav, use_trash=True)
                if success:
                    deleted_files.add(unfav)
                    deleted_count += 1
                else:
                    failed_count += 1

            pct = int(((idx + 1) / total_pairs) * 100)
            self.progress_bar.setValue(pct)
            self.lbl_status.setText(f"Deduplicating: {idx + 1} / {total_pairs} pairs ({deleted_count} files removed)")
            QApplication.processEvents()

        # Remove all pairs referencing deleted files
        self.pairs_data = [
            p for p in self.pairs_data
            if p["file_a"] not in deleted_files and p["file_b"] not in deleted_files
            and os.path.exists(p["file_a"]) and os.path.exists(p["file_b"])
        ]

        self.list_pairs.setEnabled(True)
        self.comparison_widget.setEnabled(True)
        self.btn_scan.setEnabled(True)
        self._refresh_pairs_list()

        self.progress_bar.setValue(100)
        self.lbl_status.setText(f"Deduplication complete: {deleted_count} files removed.")

        if not auto_confirm:
            QMessageBox.information(
                self,
                "Deduplication Complete",
                f"Auto-deduplication finished!\n\n"
                f"• Processed pairs: {total_pairs}\n"
                f"• Files safely moved to Trash: {deleted_count}"
                + (f"\n• Failed deletions: {failed_count}" if failed_count > 0 else "")
            )

    def _on_skip_pair(self):
        """Advances to the next matched pair in the list."""
        if not self.pairs_data:
            return

        if self.current_pair_index + 1 < len(self.pairs_data):
            self.list_pairs.setCurrentRow(self.current_pair_index + 1)
        else:
            QMessageBox.information(self, "End of List", "You have reviewed all matched pairs!")

    def _refresh_pairs_list(self):
        """Refreshes the pairs list UI after a file deletion and selects the next available pair."""
        self.btn_auto_dedup.setEnabled(bool(self.pairs_data))

        if not self.pairs_data:
            self.list_pairs.blockSignals(True)
            self.list_pairs.clear()
            self.list_pairs.blockSignals(False)
            self.lbl_list_header.setText("Matched Pairs Found (0)")
            self.current_pair_index = -1
            self.comparison_widget.clear()
            return

        # Calculate target row before list_pairs.clear() signal resets current_pair_index
        target_row = max(0, min(self.current_pair_index, len(self.pairs_data) - 1))

        self.list_pairs.blockSignals(True)
        self.list_pairs.clear()
        self.lbl_list_header.setText(f"Matched Pairs Found ({len(self.pairs_data)})")

        for idx, p in enumerate(self.pairs_data):
            fn_a = os.path.basename(p["file_a"])
            fn_b = os.path.basename(p["file_b"])
            item_text = f"#{idx+1} [{p['similarity']:.1f}% Similarity]\n• {fn_a}\n• {fn_b}"
            item = QListWidgetItem(item_text)
            self.list_pairs.addItem(item)

        self.list_pairs.blockSignals(False)
        self.list_pairs.setCurrentRow(target_row)
        self._on_pair_selected(target_row)

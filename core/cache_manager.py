"""
Background Image & Metadata Prefetch Cache Manager

Author: Cristiano Casadei
Description: Manages asynchronous thread-pool prefetching of QImage instances
             and image metadata for upcoming duplicate pairs to enable instant UI switching.
"""

import os
from typing import Dict, Any, Tuple, Optional, List
from concurrent.futures import ThreadPoolExecutor
from PySide6.QtGui import QImage, QImageReader
from PySide6.QtCore import QObject, Signal
from core.file_manager import get_image_metadata


class ImageCacheManager(QObject):
    """
    Asynchronous prefetch cache for QImage and metadata objects.
    Maintains pre-loaded images for upcoming pairs in memory.
    """

    # Signal emitted when a background prefetch task finishes loading a pair
    pair_preloaded = Signal(str, str)  # (file_a, file_b)

    def __init__(self, max_workers: int = 4, parent=None):
        super().__init__(parent)
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        self._cache: Dict[str, Dict[str, Any]] = {}  # {path: {"qimage": QImage, "meta": dict}}

    def get_cached_item(self, file_path: str) -> Tuple[Optional[QImage], Optional[dict]]:
        """
        Retrieves cached QImage and metadata if present in RAM, otherwise loads synchronously.
        """
        if not file_path:
            return None, None

        if file_path in self._cache:
            item = self._cache[file_path]
            return item.get("qimage"), item.get("meta")

        # Fallback synchronous load if missing from cache
        qimg, meta = self._load_single_file(file_path)
        if qimg and meta:
            self._cache[file_path] = {"qimage": qimg, "meta": meta}
        return qimg, meta

    def _load_single_file(self, file_path: str) -> Tuple[Optional[QImage], dict]:
        """Loads QImage and metadata dictionary for a single file path."""
        meta = get_image_metadata(file_path)
        qimg = None
        if os.path.exists(file_path):
            try:
                reader = QImageReader(file_path)
                reader.setAutoTransform(True)
                img = reader.read()
                if not img.isNull():
                    qimg = img
            except Exception:
                pass
        return qimg, meta

    def prefetch_upcoming_pairs(self, pairs_data: List[dict], current_index: int, window_size: int = 20):
        """
        Submits background prefetch tasks for the next `window_size` pairs
        starting at `current_index`.
        """
        if not pairs_data or current_index < 0:
            return

        end_index = min(len(pairs_data), current_index + window_size + 1)
        target_pairs = pairs_data[current_index:end_index]

        # Determine active set of file paths to keep in cache
        active_paths = set()
        for p in target_pairs:
            active_paths.add(p["file_a"])
            active_paths.add(p["file_b"])

        # Evict old cached items outside the active window to manage RAM usage
        keys_to_evict = [k for k in self._cache if k not in active_paths]
        for k in keys_to_evict:
            del self._cache[k]

        # Submit tasks for paths not yet cached
        for p in target_pairs:
            fa, fb = p["file_a"], p["file_b"]
            self._executor.submit(self._prefetch_pair, fa, fb)

    def _prefetch_pair(self, file_a: str, file_b: str):
        """Background worker method loading pair files into cache."""
        for path in (file_a, file_b):
            if path and path not in self._cache:
                qimg, meta = self._load_single_file(path)
                if qimg and meta:
                    self._cache[path] = {"qimage": qimg, "meta": meta}

        self.pair_preloaded.emit(file_a, file_b)

    def clear(self):
        """Clears all cached images and metadata from memory."""
        self._cache.clear()

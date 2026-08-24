"""
Image Directory Scanner & Background Worker Thread

Author: Cristiano Casadei
Description: Provides recursive directory image discovery, multi-core or single-thread batch hashing,
             vectorized pairwise similarity evaluation, and PySide6 QThread asynchronous progress updates.
"""

import os
import concurrent.futures
import numpy as np
from typing import List, Dict, Any, Callable, Optional
from PySide6.QtCore import QThread, Signal
from core.hasher import compute_image_hash, hash_to_bitarray
from core.file_manager import SUPPORTED_EXTENSIONS_TUPLE


def get_optimal_worker_count(multithread: bool = True, min_workers: int = 1, max_workers: int = 32) -> int:
    """
    Calculates the worker thread count based on CPU core count and multithreading configuration.
    If multithread is False, returns a fixed 1 worker.

    :param multithread: Whether multi-threading is enabled.
    :param min_workers: Minimum worker count when multithread is enabled.
    :param max_workers: Maximum worker count cap when multithread is enabled.
    :return: Number of worker threads to spawn.
    """
    if not multithread:
        return 1
    cpu_cores = os.cpu_count() or 4
    return max(min_workers, min(max_workers, cpu_cores))


def collect_image_files(directory: str, recursive: bool = True, multithread: bool = True) -> List[str]:
    """
    Scans a directory path and collects all image file paths matching supported extensions.
    Uses multi-threaded os.scandir if multithread=True, otherwise uses single-threaded traversal.

    :param directory: Local or remote folder path.
    :param recursive: If True, recursively scans subdirectories.
    :param multithread: If True, uses parallel multi-threaded directory traversal.
    :return: List of full image file paths.
    """
    if not os.path.exists(directory):
        return []

    if not recursive:
        image_paths = []
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    try:
                        if entry.is_file(follow_symlinks=False) and entry.name.lower().endswith(SUPPORTED_EXTENSIONS_TUPLE):
                            image_paths.append(entry.path)
                    except Exception:
                        pass
        except Exception:
            pass
        return image_paths

    max_workers = get_optimal_worker_count(multithread, min_workers=1, max_workers=16)

    # Single-threaded directory traversal
    if max_workers == 1:
        image_paths = []
        stack = [directory]
        while stack:
            current_dir = stack.pop()
            try:
                with os.scandir(current_dir) as entries:
                    for entry in entries:
                        try:
                            if entry.is_file(follow_symlinks=False):
                                if entry.name.lower().endswith(SUPPORTED_EXTENSIONS_TUPLE):
                                    image_paths.append(entry.path)
                            elif entry.is_dir(follow_symlinks=False):
                                stack.append(entry.path)
                        except Exception:
                            pass
            except Exception:
                pass
        return image_paths

    # Multi-threaded directory traversal
    image_paths = []

    def scan_single_dir(dir_path: str):
        found_files = []
        found_subdirs = []
        try:
            with os.scandir(dir_path) as entries:
                for entry in entries:
                    try:
                        if entry.is_file(follow_symlinks=False):
                            if entry.name.lower().endswith(SUPPORTED_EXTENSIONS_TUPLE):
                                found_files.append(entry.path)
                        elif entry.is_dir(follow_symlinks=False):
                            found_subdirs.append(entry.path)
                    except Exception:
                        pass
        except Exception:
            pass
        return found_files, found_subdirs

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        pending_dirs = [directory]
        while pending_dirs:
            futures = [executor.submit(scan_single_dir, d) for d in pending_dirs]
            pending_dirs = []
            for f in futures:
                try:
                    files, subdirs = f.result()
                    image_paths.extend(files)
                    pending_dirs.extend(subdirs)
                except Exception:
                    pass

    return image_paths


def scan_directory_for_pairs(
    directory: str, 
    threshold_pct: float = 90.0, 
    recursive: bool = True,
    multithread: bool = True,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
    is_cancelled: Optional[Callable[[], bool]] = None
) -> List[Dict[str, Any]]:
    """
    Scans directory images using multi-core parallel or single-threaded processing
    for both image hashing and vectorized pairwise similarity comparisons.

    :param directory: Target folder path.
    :param threshold_pct: Minimum similarity percentage threshold (0-100%).
    :param recursive: Include subdirectories if True.
    :param multithread: If True, utilizes multi-threaded parallel execution across CPU cores.
                        If False, uses a single worker thread (1 core).
    :param progress_callback: Optional callback fn(current, total, filename) for progress tracking.
    :param is_cancelled: Optional callback fn() -> bool to check for scan cancellation request.
    :return: List of pair dictionaries sorted by similarity descending:
             [{"file_a": str, "file_b": str, "similarity": float}]
    """
    file_paths = collect_image_files(directory, recursive, multithread)
    total_files = len(file_paths)
    if total_files < 2:
        return []

    workers = get_optimal_worker_count(multithread, min_workers=1, max_workers=32)

    # Step 1: Image hashing (single-threaded or multi-threaded)
    computed_hashes = []

    if workers == 1:
        for idx, path in enumerate(file_paths):
            if is_cancelled and is_cancelled():
                return []
            try:
                h = compute_image_hash(path)
                if h is not None:
                    computed_hashes.append((path, h))
            except Exception:
                pass
            if progress_callback:
                progress_callback(idx + 1, total_files, os.path.basename(path))
    else:
        processed_count = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            future_to_path = {
                executor.submit(compute_image_hash, path): path 
                for path in file_paths
            }

            for future in concurrent.futures.as_completed(future_to_path):
                if is_cancelled and is_cancelled():
                    executor.shutdown(wait=False, cancel_futures=True)
                    return []

                path = future_to_path[future]
                processed_count += 1

                try:
                    h = future.result()
                    if h is not None:
                        computed_hashes.append((path, h))
                except Exception:
                    pass

                if progress_callback:
                    progress_callback(processed_count, total_files, os.path.basename(path))

    num_computed = len(computed_hashes)
    if num_computed < 2:
        return []

    # Step 2: Vectorized pairwise similarity matching
    paths_list = [p for p, _ in computed_hashes]
    hash_matrix = np.array([hash_to_bitarray(h) for _, h in computed_hashes], dtype=bool)

    # Maximum differing bits allowed for similarity >= threshold_pct
    max_dist = int((1.0 - (threshold_pct / 100.0)) * 128.0)

    def compare_chunk(start_idx: int, end_idx: int) -> List[Dict[str, Any]]:
        """Worker function processing a chunk of outer loop indices."""
        chunk_pairs = []
        for i in range(start_idx, end_idx):
            if is_cancelled and is_cancelled():
                break

            # Vectorized Hamming distance comparison of row i against all remaining rows j > i
            diffs = np.count_nonzero(hash_matrix[i] != hash_matrix[i + 1:], axis=1)
            valid_offsets = np.where(diffs <= max_dist)[0]

            for offset in valid_offsets:
                j = i + 1 + offset
                dist = diffs[offset]
                sim = round((1.0 - (dist / 128.0)) * 100.0, 2)
                chunk_pairs.append({
                    "file_a": paths_list[i],
                    "file_b": paths_list[j],
                    "similarity": sim
                })

        return chunk_pairs

    matched_pairs = []

    if workers == 1:
        matched_pairs = compare_chunk(0, num_computed - 1)
    else:
        # Partition outer loop range [0, num_computed - 1) into CPU worker chunks
        chunk_size = max(1, (num_computed - 1) // workers)
        chunk_ranges = [
            (s, min(num_computed - 1, s + chunk_size))
            for s in range(0, num_computed - 1, chunk_size)
        ]

        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [
                executor.submit(compare_chunk, start_idx, end_idx) 
                for start_idx, end_idx in chunk_ranges
            ]

            for future in concurrent.futures.as_completed(futures):
                if is_cancelled and is_cancelled():
                    executor.shutdown(wait=False, cancel_futures=True)
                    return []
                try:
                    matched_pairs.extend(future.result())
                except Exception:
                    pass

    # Sort matched pairs by similarity percentage descending
    matched_pairs.sort(key=lambda x: x["similarity"], reverse=True)
    return matched_pairs


class ImageScannerThread(QThread):
    """
    Asynchronous PySide6 QThread worker for running directory scanning
    in background without blocking the GUI looper.
    """

    # Signals for GUI communication
    progress_updated = Signal(int, int, str)  # (current_count, total_count, current_filename)
    scan_finished = Signal(list)              # (matched_pairs_list)
    scan_error = Signal(str)                  # (error_message)

    def __init__(
        self, 
        directory: str, 
        threshold_pct: float = 90.0, 
        recursive: bool = True, 
        multithread: bool = True,
        parent=None
    ):
        super().__init__(parent)
        self.directory = directory
        self.threshold_pct = threshold_pct
        self.recursive = recursive
        self.multithread = multithread
        self._cancel_requested = False

    def cancel(self):
        """Flags the thread worker to abort execution gracefully."""
        self._cancel_requested = True

    def run(self):
        """Executes the background scan workflow."""
        try:
            pairs = scan_directory_for_pairs(
                directory=self.directory,
                threshold_pct=self.threshold_pct,
                recursive=self.recursive,
                multithread=self.multithread,
                progress_callback=lambda cur, tot, fn: self.progress_updated.emit(cur, tot, fn),
                is_cancelled=lambda: self._cancel_requested
            )
            if not self._cancel_requested:
                self.scan_finished.emit(pairs)
        except Exception as e:
            self.scan_error.emit(str(e))

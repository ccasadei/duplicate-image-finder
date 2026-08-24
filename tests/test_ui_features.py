import os
import pytest
from PIL import Image
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow
from ui.comparison_widget import SideBySideComparisonWidget
from core.cache_manager import ImageCacheManager
from core.file_manager import normalize_pair_order

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app

def test_normalize_pair_order(tmp_path):
    img_large_path = os.path.join(tmp_path, "norm_large.jpg")
    img_small_path = os.path.join(tmp_path, "norm_small.jpg")

    Image.new("RGB", (1000, 800), color=(100, 100, 100)).save(img_large_path)
    Image.new("RGB", (300, 200), color=(100, 100, 100)).save(img_small_path)

    # Large A, Small B -> Unfavorable should be small
    unfav, fav, _, _, is_lower = normalize_pair_order(img_large_path, img_small_path)
    assert unfav == img_small_path
    assert fav == img_large_path
    assert is_lower is True

    # Small A, Large B -> Unfavorable is still small (stays A)
    unfav, fav, _, _, is_lower = normalize_pair_order(img_small_path, img_large_path)
    assert unfav == img_small_path
    assert fav == img_large_path
    assert is_lower is True

def test_comparison_widget_candidate_always_on_left(qapp, tmp_path):
    img_large_path = os.path.join(tmp_path, "large.jpg")
    img_small_path = os.path.join(tmp_path, "small.jpg")

    img_large = Image.new("RGB", (1000, 800), color=(100, 100, 100))
    img_large.save(img_large_path)

    img_small = Image.new("RGB", (300, 200), color=(100, 100, 100))
    img_small.save(img_small_path)

    widget = SideBySideComparisonWidget()
    
    # Large A, Small B -> Small B should be swapped to Image A so lower quality is ALWAYS on the Left (Image A)
    widget.set_pair(img_large_path, img_small_path, 95.0)
    assert widget.file_a == img_small_path
    assert widget.file_b == img_large_path
    assert "[Suggested Deletion" in widget.box_a.title()
    assert "[Suggested Deletion" not in widget.box_b.title()

    # Small A, Large B -> Small A is already Image A, so no swap needed
    widget.set_pair(img_small_path, img_large_path, 95.0)
    assert widget.file_a == img_small_path
    assert widget.file_b == img_large_path
    assert "[Suggested Deletion" in widget.box_a.title()
    assert "[Suggested Deletion" not in widget.box_b.title()

    # Clear widget
    widget.clear()
    assert widget.file_a == ""
    assert widget.file_b == ""

def test_cache_manager_prefetch(qapp, tmp_path):
    f1 = os.path.join(tmp_path, "c1.jpg")
    f2 = os.path.join(tmp_path, "c2.jpg")
    Image.new("RGB", (200, 200), color=(50, 50, 50)).save(f1)
    Image.new("RGB", (200, 200), color=(50, 50, 50)).save(f2)

    cache = ImageCacheManager()
    pairs = [{"file_a": f1, "file_b": f2, "similarity": 99.0}]

    cache.prefetch_upcoming_pairs(pairs, 0, window_size=5)
    
    # Retrieve cached item
    qimg, meta = cache.get_cached_item(f1)
    assert meta is not None
    assert meta["filename"] == "c1.jpg"

def test_multithread_checkbox(qapp):
    window = MainWindow()
    assert hasattr(window, "chk_multithread")
    assert window.chk_multithread.text() == "Multi-Thread Scan"
    assert window.chk_multithread.isChecked() is True

def test_auto_confirm_deletion_checkbox(qapp):
    window = MainWindow()
    assert hasattr(window, "chk_auto_confirm")
    assert window.chk_auto_confirm.text() == "Auto-Confirm Deletion"

def test_auto_confirm_deletion_advances_to_next_pair(qapp, tmp_path):
    f1 = os.path.join(tmp_path, "f1.jpg")
    f2 = os.path.join(tmp_path, "f2.jpg")
    f3 = os.path.join(tmp_path, "f3.jpg")

    Image.new("RGB", (100, 100), color=(10, 10, 10)).save(f1)
    Image.new("RGB", (100, 100), color=(10, 10, 10)).save(f2)
    Image.new("RGB", (100, 100), color=(10, 10, 10)).save(f3)

    window = MainWindow()
    window.chk_auto_confirm.setChecked(True)

    pairs = [
        {"file_a": f1, "file_b": f2, "similarity": 99.0},
        {"file_a": f2, "file_b": f3, "similarity": 98.0},
    ]

    window._on_scan_finished(pairs)
    assert window.list_pairs.count() == 2
    assert window.current_pair_index == 0

    # Delete f1 (file_a of pair 0)
    window._on_delete_image_a(f1)

    # Pair 0 (containing f1) is removed, remaining pair is now index 0
    assert len(window.pairs_data) == 1
    assert window.list_pairs.count() == 1
    assert window.current_pair_index == 0
    assert window.comparison_widget.file_a == f2
    assert window.comparison_widget.file_b == f3

def test_auto_deduplicate_all_workflow(qapp, tmp_path):
    # Create 2 pairs: pair1 has small_1 & large_1, pair2 has small_2 & large_2
    p1_small = os.path.join(tmp_path, "p1_small.jpg")
    p1_large = os.path.join(tmp_path, "p1_large.jpg")
    p2_small = os.path.join(tmp_path, "p2_small.jpg")
    p2_large = os.path.join(tmp_path, "p2_large.jpg")

    Image.new("RGB", (200, 200), color=(10, 10, 10)).save(p1_small)
    Image.new("RGB", (800, 800), color=(10, 10, 10)).save(p1_large)
    Image.new("RGB", (150, 150), color=(20, 20, 20)).save(p2_small)
    Image.new("RGB", (900, 900), color=(20, 20, 20)).save(p2_large)

    window = MainWindow()
    # Initially button should be disabled
    assert window.btn_auto_dedup.isEnabled() is False

    window.chk_auto_confirm.setChecked(True)

    # Pass pairs in mixed order
    pairs = [
        {"file_a": p1_large, "file_b": p1_small, "similarity": 99.0},
        {"file_a": p2_small, "file_b": p2_large, "similarity": 98.0},
    ]

    window._on_scan_finished(pairs)
    # Button should now be enabled
    assert window.btn_auto_dedup.isEnabled() is True
    assert len(window.pairs_data) == 2

    # In normalized pairs, file_a should be the small (unfavorable) one
    assert window.pairs_data[0]["file_a"] == p1_small
    assert window.pairs_data[0]["file_b"] == p1_large
    assert window.pairs_data[1]["file_a"] == p2_small
    assert window.pairs_data[1]["file_b"] == p2_large

    # Run auto-deduplication
    window._on_auto_deduplicate()

    # Both small files should be deleted (or moved to trash), large files preserved
    assert not os.path.exists(p1_small)
    assert not os.path.exists(p2_small)
    assert os.path.exists(p1_large)
    assert os.path.exists(p2_large)

    # Pairs data should now be empty and button disabled
    assert len(window.pairs_data) == 0
    assert window.list_pairs.count() == 0
    assert window.btn_auto_dedup.isEnabled() is False
    assert window.progress_bar.value() == 100
    assert "Deduplication complete" in window.lbl_status.text()

import os
import pytest
from PIL import Image
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow
from ui.comparison_widget import SideBySideComparisonWidget

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app

def test_comparison_widget_candidate_highlighting(qapp, tmp_path):
    img_large_path = os.path.join(tmp_path, "large.jpg")
    img_small_path = os.path.join(tmp_path, "small.jpg")

    img_large = Image.new("RGB", (1000, 800), color=(100, 100, 100))
    img_large.save(img_large_path)

    img_small = Image.new("RGB", (300, 200), color=(100, 100, 100))
    img_small.save(img_small_path)

    widget = SideBySideComparisonWidget()
    
    # Large A, Small B -> B should be candidate for deletion
    widget.set_pair(img_large_path, img_small_path, 95.0)
    assert "[Suggested Deletion" in widget.box_b.title()
    assert "[Suggested Deletion" not in widget.box_a.title()

    # Small A, Large B -> A should be candidate for deletion
    widget.set_pair(img_small_path, img_large_path, 95.0)
    assert "[Suggested Deletion" in widget.box_a.title()
    assert "[Suggested Deletion" not in widget.box_b.title()

    # Clear widget
    widget.clear()
    assert widget.file_a == ""
    assert widget.file_b == ""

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

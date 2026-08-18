import os
import pytest
from PIL import Image
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app

def test_main_window_instantiation(qapp, tmp_path):
    img1_path = os.path.join(tmp_path, "orig.jpg")
    img2_path = os.path.join(tmp_path, "copy_scaled.jpg")

    img1 = Image.new("RGB", (1000, 800), color=(200, 100, 50))
    img1.save(img1_path)

    img2 = Image.new("RGB", (400, 320), color=(200, 100, 50))
    img2.save(img2_path)

    window = MainWindow()
    window.txt_dir.setText(str(tmp_path))
    assert window.txt_dir.text() == str(tmp_path)
    assert window.spin_threshold.value() == 90

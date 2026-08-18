import os
import pytest
from PIL import Image
from core.file_manager import get_image_metadata, delete_file

def test_get_image_metadata(tmp_path):
    img_path = os.path.join(tmp_path, "meta_test.png")
    img = Image.new("RGB", (1000, 500), color=(100, 100, 100))
    img.save(img_path)

    meta = get_image_metadata(img_path)
    assert meta["width"] == 1000
    assert meta["height"] == 500
    assert meta["dimensions"] == "1000 x 500 px"
    assert "KB" in meta["file_size_str"] or "MB" in meta["file_size_str"] or "B" in meta["file_size_str"]
    assert meta["exists"] is True

def test_get_metadata_nonexistent(tmp_path):
    fake_path = os.path.join(tmp_path, "nonexistent.jpg")
    meta = get_image_metadata(fake_path)
    assert meta["exists"] is False
    assert meta["dimensions"] == "0 x 0 px"

def test_delete_file_permanent(tmp_path):
    img_path = os.path.join(tmp_path, "delete_me.txt")
    with open(img_path, "w") as f:
        f.write("test data")

    success, msg = delete_file(img_path, use_trash=False)
    assert success is True
    assert not os.path.exists(img_path)

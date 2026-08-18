import os
import pytest
from PIL import Image, ImageDraw
from core.scanner import scan_directory_for_pairs

def test_scan_directory_for_pairs(tmp_path):
    sub_dir = os.path.join(tmp_path, "subdir")
    os.makedirs(sub_dir, exist_ok=True)

    # Create image 1 (Pattern A)
    img1_path = os.path.join(tmp_path, "img_a.jpg")
    img1 = Image.new("RGB", (600, 400), color=(255, 255, 255))
    draw1 = ImageDraw.Draw(img1)
    draw1.rectangle([50, 50, 300, 300], fill=(255, 0, 0))
    img1.save(img1_path)

    # Create image 2 (Resized copy of Pattern A in subdirectory)
    img2_path = os.path.join(sub_dir, "img_a_scaled.jpg")
    img2 = img1.resize((200, 133))
    img2.save(img2_path)

    # Create image 3 (Different pattern)
    img3_path = os.path.join(tmp_path, "img_b_different.jpg")
    img3 = Image.new("RGB", (600, 400), color=(0, 0, 0))
    draw3 = ImageDraw.Draw(img3)
    draw3.ellipse([100, 100, 500, 300], fill=(0, 255, 0))
    img3.save(img3_path)

    # Scan directory recursively with 90% threshold
    pairs = scan_directory_for_pairs(str(tmp_path), threshold_pct=90.0, recursive=True)
    
    assert len(pairs) == 1
    p = pairs[0]
    assert p["similarity"] >= 90.0
    found_paths = {p["file_a"], p["file_b"]}
    assert img1_path in found_paths
    assert img2_path in found_paths

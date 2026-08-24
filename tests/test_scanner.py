import os
import pytest
from PIL import Image, ImageDraw
from core.scanner import scan_directory_for_pairs, get_optimal_worker_count, collect_image_files


def test_get_optimal_worker_count():
    assert get_optimal_worker_count(multithread=False) == 1
    multi_count = get_optimal_worker_count(multithread=True, min_workers=1, max_workers=16)
    assert multi_count >= 1
    assert multi_count <= 16


def test_scan_directory_for_pairs_multithread_and_single_thread(tmp_path):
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

    # Test file collection in single-thread and multi-thread modes
    files_single = collect_image_files(str(tmp_path), recursive=True, multithread=False)
    files_multi = collect_image_files(str(tmp_path), recursive=True, multithread=True)
    assert len(files_single) == 3
    assert len(files_multi) == 3

    # Scan directory recursively with multi-thread
    pairs_multi = scan_directory_for_pairs(str(tmp_path), threshold_pct=90.0, recursive=True, multithread=True)
    assert len(pairs_multi) == 1
    assert pairs_multi[0]["similarity"] >= 90.0

    # Scan directory recursively with single-thread
    pairs_single = scan_directory_for_pairs(str(tmp_path), threshold_pct=90.0, recursive=True, multithread=False)
    assert len(pairs_single) == 1
    assert pairs_single[0]["similarity"] >= 90.0

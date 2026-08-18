import os
import pytest
from PIL import Image, ImageDraw
from core.hasher import compute_image_hash, calculate_similarity, is_similar

@pytest.fixture
def sample_images(tmp_path):
    """
    Creates temporary test images with distinct visual patterns:
    - img1: Original patterned image (800x600)
    - img2: Resized version of img1 (200x150)
    - img3: Image with a completely different visual pattern (800x600)
    """
    # Image 1: Blue rectangle on white canvas
    img1_path = os.path.join(tmp_path, "img1.jpg")
    img1 = Image.new("RGB", (800, 600), color=(255, 255, 255))
    draw1 = ImageDraw.Draw(img1)
    draw1.rectangle([100, 100, 400, 400], fill=(0, 0, 255))
    draw1.ellipse([450, 200, 700, 500], fill=(255, 0, 0))
    img1.save(img1_path)

    # Image 2: Scaled version of Image 1
    img2_path = os.path.join(tmp_path, "img2.jpg")
    img2 = img1.resize((200, 150))
    img2.save(img2_path)

    # Image 3: Completely different pattern (Green diagonal lines)
    img3_path = os.path.join(tmp_path, "img3.jpg")
    img3 = Image.new("RGB", (800, 600), color=(0, 0, 0))
    draw3 = ImageDraw.Draw(img3)
    for i in range(0, 800, 20):
        draw3.line([(i, 0), (i + 100, 600)], fill=(0, 255, 0), width=5)
    img3.save(img3_path)

    return img1_path, img2_path, img3_path

def test_identical_and_scaled_images(sample_images):
    img1_path, img2_path, img3_path = sample_images

    h1 = compute_image_hash(img1_path)
    h2 = compute_image_hash(img2_path)
    h3 = compute_image_hash(img3_path)

    assert h1 is not None
    assert h2 is not None
    assert h3 is not None

    # Scaled version of the same image should have high similarity (>= 90%)
    sim_1_2 = calculate_similarity(h1, h2)
    assert sim_1_2 >= 90.0

    # Completely different pattern image should have lower similarity (< 80%)
    sim_1_3 = calculate_similarity(h1, h3)
    assert sim_1_3 < 80.0

    similar, score = is_similar(h1, h2, threshold_pct=90.0)
    assert similar is True
    assert score == sim_1_2

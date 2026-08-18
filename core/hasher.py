"""
Perceptual Hashing & Similarity Module

Author: Cristiano Casadei
Description: Provides dimension-independent image content hashing (pHash + dHash)
             and Hamming-distance based similarity percentage calculations.
"""

from typing import Optional, Tuple
from PIL import Image
import imagehash
import numpy as np


def hash_to_bitarray(hash_tuple: Tuple[imagehash.ImageHash, imagehash.ImageHash]) -> np.ndarray:
    """
    Converts a (pHash, dHash) tuple into a 128-element boolean NumPy array
    for high-speed SIMD bitwise parallel comparisons.

    :param hash_tuple: Tuple containing (pHash, dHash) ImageHash objects.
    :return: 1D boolean NumPy array containing 128 bit flags.
    """
    phash, dhash = hash_tuple
    return np.concatenate([phash.hash.flatten(), dhash.hash.flatten()])


def compute_image_hash(image_path: str) -> Optional[Tuple[imagehash.ImageHash, imagehash.ImageHash]]:
    """
    Computes perceptual hash (pHash) and difference hash (dHash) for an image file.

    :param image_path: Full file system path to the target image file.
    :return: A tuple containing (pHash, dHash) objects, or None if the image cannot be read.
    """
    try:
        with Image.open(image_path) as img:
            # Convert image to RGB format to standardize color channels
            img_rgb = img.convert("RGB")
            
            # Compute 64-bit perceptual hash and 64-bit difference hash
            phash = imagehash.phash(img_rgb)
            dhash = imagehash.dhash(img_rgb)
            
            return (phash, dhash)
    except Exception:
        # Return None gracefully if file is corrupted or not a valid image format
        return None


def calculate_similarity(hash_a: Tuple[imagehash.ImageHash, imagehash.ImageHash], 
                         hash_b: Tuple[imagehash.ImageHash, imagehash.ImageHash]) -> float:
    """
    Calculates percentage visual similarity between two image hash tuples.
    Combines the Hamming distance of both pHash (64-bit) and dHash (64-bit).

    :param hash_a: First (pHash, dHash) tuple.
    :param hash_b: Second (pHash, dHash) tuple.
    :return: Percentage similarity score from 0.0% to 100.0%.
    """
    if hash_a is None or hash_b is None:
        return 0.0

    # Subtracting ImageHash instances computes the Hamming distance (number of differing bits)
    p_dist = hash_a[0] - hash_b[0]  # Max 64 bits
    d_dist = hash_a[1] - hash_b[1]  # Max 64 bits

    total_bits = 128  # Combined 64 + 64 bits
    total_dist = p_dist + d_dist

    # Map distance to similarity percentage
    similarity = (1.0 - (total_dist / total_bits)) * 100.0
    return round(max(0.0, min(100.0, similarity)), 2)


def is_similar(hash_a: Tuple[imagehash.ImageHash, imagehash.ImageHash], 
               hash_b: Tuple[imagehash.ImageHash, imagehash.ImageHash], 
               threshold_pct: float) -> Tuple[bool, float]:
    """
    Determines whether two image hash tuples exceed a given similarity percentage threshold.

    :param hash_a: First (pHash, dHash) tuple.
    :param hash_b: Second (pHash, dHash) tuple.
    :param threshold_pct: Minimum similarity percentage (e.g., 90.0).
    :return: Tuple (is_similar: bool, similarity_score: float).
    """
    score = calculate_similarity(hash_a, hash_b)
    return (score >= threshold_pct, score)

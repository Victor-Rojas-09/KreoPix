"""
Unit tests for pure image transforms (core/library/transform layer).

These functions are NumPy/OpenCV based and UI-free, so they run headless.
"""
import numpy as np
import pytest

from core.library.transform.resize import ImageReduction, ImageUpscale
from core.library.transform.rotation import ImageRotator


class TestImageRotator:
    """Rotation geometry and alpha preservation."""

    def test_rotating_90_degrees_swaps_dimensions(self):
        img = np.zeros((20, 40, 3), dtype=np.uint8)
        result = ImageRotator().apply(img, 90)

        assert result.shape[:2] == (40, 20)

    def test_full_turn_keeps_dimensions(self):
        img = np.zeros((20, 40, 3), dtype=np.uint8)
        result = ImageRotator().apply(img, 360)

        assert result.shape[:2] == (20, 40)

    def test_rgba_input_keeps_four_channels(self):
        img = np.zeros((10, 10, 4), dtype=np.uint8)
        result = ImageRotator().apply(img, 45)

        assert result.ndim == 3
        assert result.shape[2] == 4

    def test_transparent_border_stays_transparent_in_rgba(self):
        img = np.full((10, 10, 4), 255, dtype=np.uint8)
        result = ImageRotator().apply(img, 45)

        # Corners of the expanded canvas are outside the original image.
        assert result[0, 0, 3] == 0

    def test_grayscale_stays_two_dimensional(self):
        img = np.zeros((10, 10), dtype=np.uint8)
        result = ImageRotator().apply(img, 30)

        assert result.ndim == 2

    def test_zero_rotation_preserves_size(self):
        img = np.zeros((10, 15, 3), dtype=np.uint8)
        result = ImageRotator().apply(img, 0)

        assert result.shape == img.shape


class TestImageReduction:
    """Downsampling by pixel decimation."""

    def test_reduces_dimensions_by_factor(self):
        img = np.arange(64, dtype=np.uint8).reshape(8, 8)
        result = ImageReduction().apply(img, 2)

        assert result.shape == (4, 4)
        assert result[0, 0] == img[0, 0]
        assert result[1, 1] == img[2, 2]

    @pytest.mark.parametrize("factor", [0, -1, 2.5, "2"])
    def test_rejects_invalid_factors(self, factor):
        img = np.zeros((4, 4), dtype=np.uint8)

        with pytest.raises(ValueError):
            ImageReduction().apply(img, factor)


class TestImageUpscale:
    """Upscaling by pixel replication."""

    def test_dimensions_scale_by_factor(self):
        img = np.array([[1, 2], [3, 4]], dtype=np.uint8)
        result = ImageUpscale().apply(img, 3)

        assert result.shape == (6, 6)
        # Each pixel becomes a 3x3 block of identical pixels.
        assert result[0, 0] == 1
        assert result[1, 1] == 1
        assert result[0, 3] == 2
        assert result[5, 5] == 4

    @pytest.mark.parametrize("factor", [0, -2, 1.5])
    def test_rejects_invalid_factors(self, factor):
        img = np.zeros((2, 2), dtype=np.uint8)

        with pytest.raises(ValueError):
            ImageUpscale().apply(img, factor)

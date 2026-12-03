"""
Unit tests for colour adjustments (core/library/color layer).

Each adjuster follows the same interface (``apply(img)``), so they can
be exercised generically through a common base class.
"""
import numpy as np
import pytest

from core.library.color.adjustments import (
    BlueAdjust,
    BrightnessAdjust,
    GreenAdjust,
    RedAdjust,
)


class TestBrightnessAdjust:
    """Global brightness with clipping to [0, 255]."""

    @pytest.mark.parametrize("value,expected", [
        (0, 100),   # no change
        (50, 150),  # brighter
        (-30, 70),  # darker
        (200, 255), # clipped at white
        (-200, 0),  # clipped at black
    ])
    def test_brightness_with_clipping(self, value, expected):
        img = np.full((4, 4, 3), 100, dtype=np.uint8)
        result = BrightnessAdjust(value).apply(img)

        assert result.dtype == np.uint8
        assert np.all(result == expected)

    def test_does_not_mutate_input(self):
        img = np.full((4, 4), 100, dtype=np.uint8)
        BrightnessAdjust(50).apply(img)

        assert np.all(img == 100)


class TestChannelAdjusts:
    """Red/Green/Blue adjusters must only touch their own channel."""

    @pytest.mark.parametrize("adjuster_cls,channel", [
        (RedAdjust, 0),
        (GreenAdjust, 1),
        (BlueAdjust, 2),
    ])
    def test_only_target_channel_changes(self, adjuster_cls, channel):
        img = np.full((4, 4, 3), 100, dtype=np.uint8)
        result = adjuster_cls(50).apply(img)

        for c in range(3):
            expected = 150 if c == channel else 100
            assert np.all(result[:, :, c] == expected)

    @pytest.mark.parametrize("adjuster_cls,channel", [
        (RedAdjust, 0),
        (GreenAdjust, 1),
        (BlueAdjust, 2),
    ])
    def test_clips_at_255(self, adjuster_cls, channel):
        img = np.full((4, 4, 3), 250, dtype=np.uint8)
        result = adjuster_cls(100).apply(img)

        assert np.all(result[:, :, channel] == 255)
        # Other channels are untouched (still 250).
        for c in range(3):
            if c != channel:
                assert np.all(result[:, :, c] == 250)

    @pytest.mark.parametrize("adjuster_cls,channel", [
        (RedAdjust, 0),
        (GreenAdjust, 1),
        (BlueAdjust, 2),
    ])
    def test_clips_at_zero(self, adjuster_cls, channel):
        img = np.full((4, 4, 3), 5, dtype=np.uint8)
        result = adjuster_cls(-100).apply(img)

        assert np.all(result[:, :, channel] == 0)
        for c in range(3):
            if c != channel:
                assert np.all(result[:, :, c] == 5)

    @pytest.mark.parametrize("adjuster_cls", [RedAdjust, GreenAdjust, BlueAdjust])
    def test_zero_value_keeps_image(self, adjuster_cls):
        img = np.random.default_rng(0).integers(
            0, 256, size=(4, 4, 3), dtype=np.uint8
        )
        result = adjuster_cls(0).apply(img)

        assert np.array_equal(result, img)

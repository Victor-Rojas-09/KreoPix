"""
Unit tests for the Layer model (core/image layer of the architecture).

The model is UI-free, so it can be tested headless with Pillow only.
"""
from PIL import Image

from core.image.layer import Layer


class TestLayerConstruction:
    """Default layer creation and image normalisation."""

    def test_creates_transparent_layer_by_size(self):
        layer = Layer(width=64, height=32)

        assert layer.image.size == (64, 32)
        assert layer.image.mode == "RGBA"
        assert layer.image.getpixel((0, 0)) == (0, 0, 0, 0)

    def test_converts_input_to_rgba(self):
        layer = Layer(image=Image.new("RGB", (10, 10), (255, 0, 0)))

        assert layer.image.mode == "RGBA"

    def test_keeps_independent_copies_of_image(self):
        source = Image.new("RGBA", (4, 4), (1, 2, 3, 4))
        layer = Layer(image=source)

        # Mutating the source must not affect the layer (defensive copies).
        source.putpixel((0, 0), (9, 9, 9, 9))

        assert layer.image.getpixel((0, 0)) == (1, 2, 3, 4)
        assert layer.original_image.getpixel((0, 0)) == (1, 2, 3, 4)

    def test_default_attributes(self):
        layer = Layer()

        assert layer.name == "Layer"
        assert layer.visible is True
        assert layer.opacity == 100
        assert layer.filter_id == "normal"
        assert layer.filter_params == {}


class TestLayerOpacity:
    """get_image_with_opacity must scale the alpha channel only."""

    def test_full_opacity_returns_copy(self):
        layer = Layer(image=Image.new("RGBA", (4, 4), (10, 20, 30, 255)))
        result = layer.get_image_with_opacity()

        assert result is not layer.image
        assert result.getpixel((0, 0)) == (10, 20, 30, 255)

    def test_half_opacity_halves_alpha(self):
        layer = Layer(image=Image.new("RGBA", (4, 4), (10, 20, 30, 200)))
        layer.opacity = 50

        r, g, b, a = layer.get_image_with_opacity().getpixel((0, 0))

        assert a == 100
        assert (r, g, b) == (10, 20, 30)

    def test_zero_opacity_makes_alpha_zero(self):
        layer = Layer(image=Image.new("RGBA", (4, 4), (10, 20, 30, 255)))
        layer.opacity = 0

        assert layer.get_image_with_opacity().getpixel((0, 0))[3] == 0

    def test_uses_given_image_over_own(self):
        layer = Layer(image=Image.new("RGBA", (4, 4), (0, 0, 0, 255)))
        other = Image.new("RGBA", (4, 4), (50, 50, 50, 255))

        result = layer.get_image_with_opacity(image=other)

        assert result.getpixel((0, 0)) == (50, 50, 50, 255)

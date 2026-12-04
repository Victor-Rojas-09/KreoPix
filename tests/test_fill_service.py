"""Flood fill must work on copies so history snapshots stay immutable."""

from PIL import Image

from services.brushes.fill_service import FillService


class TestFillImage:
    def test_fill_image_does_not_mutate_the_input(self):
        image = Image.new("RGBA", (5, 5), (0, 0, 0, 255))
        original_pixel = image.getpixel((0, 0))

        result = FillService().fill_image(image, 0, 0, (255, 0, 0, 255))

        assert result is not image
        assert image.getpixel((0, 0)) == original_pixel
        assert result.getpixel((2, 2)) == (255, 0, 0, 255)

    def test_fill_out_of_bounds_is_a_noop_copy(self):
        image = Image.new("RGBA", (4, 4), (0, 0, 0, 255))

        result = FillService().fill_image(image, 99, 99, (1, 2, 3, 255))

        assert result is not image
        assert result.getpixel((0, 0)) == (0, 0, 0, 255)

    def test_fill_already_matching_color_is_idempotent(self):
        image = Image.new("RGBA", (4, 4), (5, 5, 5, 255))

        result = FillService().fill_image(image, 0, 0, (5, 5, 5, 255))

        assert result.getpixel((0, 0)) == (5, 5, 5, 255)

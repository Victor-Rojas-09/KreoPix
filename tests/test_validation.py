"""Document dimension and image-open validation."""

import pytest
from PIL import Image

from core.image.image_format import ImageFormat, MAX_DIMENSION
from services.images import image_service
from services.images.image_service import ImageService


class TestImageFormatDimensions:
    @pytest.mark.parametrize("width,height", [(0, 10), (10, 0), (-1, 10)])
    def test_positive_dimensions_required(self, width, height):
        with pytest.raises(ValueError):
            ImageFormat(width, height)

    def test_max_dimension_enforced(self):
        with pytest.raises(ValueError):
            ImageFormat(MAX_DIMENSION + 1, 10)

    @pytest.mark.parametrize("width,height", [("abc", 10), (None, 10), (10.5, 10)])
    def test_non_integer_dimensions_rejected(self, width, height):
        with pytest.raises(ValueError):
            ImageFormat(width, height)

    def test_default_document_is_valid(self):
        document = ImageFormat()

        assert document.get_size() == (800, 600)


class TestImageServiceValidation:
    def test_blank_format_validates_dimensions(self):
        with pytest.raises(ValueError):
            ImageService.create_blank_format(0, 100)

    def test_missing_file_raises_value_error(self, tmp_path):
        with pytest.raises(ValueError):
            ImageService.open_image_format(tmp_path / "missing.png")

    def test_corrupt_file_raises_value_error(self, tmp_path):
        path = tmp_path / "corrupt.png"
        path.write_text("nope", encoding="utf-8")

        with pytest.raises(ValueError):
            ImageService.open_image_format(str(path))

    def test_oversized_image_rejected(self, tmp_path, monkeypatch):
        path = tmp_path / "big.png"
        Image.new("RGB", (20, 20), (0, 0, 0)).save(path)
        monkeypatch.setattr(image_service, "MAX_DIMENSION", 10)

        with pytest.raises(ValueError):
            ImageService.open_image_format(str(path))

    def test_valid_image_loads(self, tmp_path):
        path = tmp_path / "ok.png"
        Image.new("RGBA", (10, 10), (1, 2, 3, 255)).save(path)

        document = ImageService.open_image_format(str(path))

        assert document.get_size() == (10, 10)

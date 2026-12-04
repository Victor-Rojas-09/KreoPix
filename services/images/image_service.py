from PIL import Image, UnidentifiedImageError

from core.image.image_format import ImageFormat, MAX_DIMENSION
from core.image.layer import Layer


class ImageService:
    """Handles image operations and layer management."""

    @staticmethod
    def create_blank_format(width=800, height=600) -> ImageFormat:
        """Create a new blank ImageFormat with a white background."""

        return ImageFormat(width, height)

    @staticmethod
    def open_image_format(path) -> ImageFormat:
        """Open, validate and wrap an image file in an ImageFormat.

        Raises:
            ValueError: when the file is not a valid image or its dimensions
                are outside the supported range.
        """

        try:
            with Image.open(path) as probe:
                probe.verify()

            with Image.open(path) as image:
                width, height = image.size

                if width <= 0 or height <= 0:
                    raise ValueError("The image has invalid dimensions.")

                if width > MAX_DIMENSION or height > MAX_DIMENSION:
                    raise ValueError(
                        f"The image is too large ({width}x{height}); the maximum "
                        f"supported dimension is {MAX_DIMENSION} px."
                    )

                return ImageFormat(image=image.convert("RGBA"))

        except ValueError:
            raise
        except Image.DecompressionBombError as exc:
            raise ValueError("The image is too large to open safely.") from exc
        except (UnidentifiedImageError, OSError, SyntaxError) as exc:
            raise ValueError(f"The file is not a valid or readable image:\n{path}") from exc

    @staticmethod
    def set_layer_visibility(layer: Layer, visible: bool):
        """Set the visibility of a layer."""

        layer.visible = visible

    @staticmethod
    def set_layer_opacity(layer: Layer, opacity: int):
        """Set the opacity of a layer."""

        layer.opacity = max(0, min(int(opacity), 100))

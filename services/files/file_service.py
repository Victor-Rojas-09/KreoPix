"""File I/O for images and editable projects.

This service is intentionally free of any UI toolkit dependency: callers
provide paths, and user-facing dialogs live in the view layer.
"""

from pathlib import Path

from PIL import Image

from core.image.image_format import ImageFormat
from services.images.image_service import ImageService


class FileServiceError(Exception):
    """User-facing file operation error (message is safe to show in a dialog)."""


class FileService:
    """Handles file I/O operations for ImageFormat documents."""

    IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp")

    def open_from_path(self, path) -> ImageFormat:
        """Open an image file from a known path and wrap it in an ImageFormat.

        Raises:
            FileServiceError: when the path is invalid or the image cannot be read.
        """

        if not path:
            raise FileServiceError("No file path was provided.")

        file_path = Path(path)

        if not file_path.exists():
            raise FileServiceError(f"File not found:\n{file_path}")

        if not file_path.is_file():
            raise FileServiceError(f"The path is not a file:\n{file_path}")

        try:
            return ImageService.open_image_format(str(file_path))
        except Exception as exc:
            raise FileServiceError(
                f"The image could not be opened:\n{file_path}\n\n{exc}"
            ) from exc

    def save_project(self, image_format: ImageFormat | None, path) -> str | None:
        """Save the document to disk as a flattened image.

        Editable project persistence is handled by the project format in a
        dedicated layer; this method keeps the current flattened-save behaviour.
        """

        if image_format is None:
            return None

        return self.export_image(image_format, path)

    def export_image(self, image_format: ImageFormat | None, path) -> str | None:
        """Composite the document and export it as a flat image file."""

        if image_format is None:
            return None

        if not path:
            raise FileServiceError("No file path was provided.")

        final_image = image_format.composite()

        if final_image is None:
            raise FileServiceError("The document has no visible layers to export.")

        file_path = Path(path)
        extension = file_path.suffix.lower()

        try:
            if extension in (".jpg", ".jpeg"):
                # JPEG does not support alpha; flatten onto a white background.
                rgba = final_image.convert("RGBA")
                background = Image.new("RGB", rgba.size, (255, 255, 255))
                background.paste(rgba, mask=rgba.getchannel("A"))
                background.save(file_path, quality=95)
            else:
                final_image.save(file_path)
        except Exception as exc:
            raise FileServiceError(
                f"The file could not be saved:\n{file_path}\n\n{exc}"
            ) from exc

        return str(file_path)

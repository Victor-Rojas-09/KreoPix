"""File I/O for images and editable projects.

This service is intentionally free of any UI toolkit dependency: callers
provide paths, and user-facing dialogs live in the view layer.
"""

from pathlib import Path

from PIL import Image

from core.image.image_format import ImageFormat
from services.files.project_serializer import (
    PROJECT_EXTENSION,
    ProjectFormatError,
    load_project,
    save_project,
)
from services.images.image_service import ImageService


class FileServiceError(Exception):
    """User-facing file operation error (message is safe to show in a dialog)."""


class FileService:
    """Handles file I/O operations for ImageFormat documents."""

    IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp")

    def open_from_path(self, path) -> ImageFormat:
        """Open an image or editable project from a known path.

        Raises:
            FileServiceError: when the path is invalid or the file cannot be read.
        """

        if not path:
            raise FileServiceError("No file path was provided.")

        file_path = Path(path)

        if not file_path.exists():
            raise FileServiceError(f"File not found:\n{file_path}")

        if not file_path.is_file():
            raise FileServiceError(f"The path is not a file:\n{file_path}")

        if file_path.suffix.lower() == PROJECT_EXTENSION:
            try:
                return load_project(file_path)
            except ProjectFormatError as exc:
                raise FileServiceError(str(exc)) from exc

        try:
            return ImageService.open_image_format(str(file_path))
        except Exception as exc:
            raise FileServiceError(
                f"The image could not be opened:\n{file_path}\n\n{exc}"
            ) from exc

    def save_project(self, image_format: ImageFormat | None, path) -> str | None:
        """Save the document as an editable ``.kpix`` project.

        Raises:
            FileServiceError: when the project cannot be written.
        """

        if image_format is None:
            return None

        if not path:
            raise FileServiceError("No file path was provided.")

        if Path(path).suffix.lower() != PROJECT_EXTENSION:
            raise FileServiceError(
                f"Projects must use the {PROJECT_EXTENSION} extension."
            )

        try:
            return save_project(image_format, path)
        except ProjectFormatError as exc:
            raise FileServiceError(str(exc)) from exc

    def export_image(self, image_format: ImageFormat | None, path) -> str | None:
        """Composite the document and export it as a flat image file."""

        if image_format is None:
            return None

        if not path:
            raise FileServiceError("No file path was provided.")

        file_path = Path(path)
        extension = file_path.suffix.lower()

        if extension not in self.IMAGE_EXTENSIONS:
            raise FileServiceError(
                "Unsupported export format. Use PNG, JPEG or BMP."
            )

        final_image = image_format.composite()

        if final_image is None:
            raise FileServiceError("The document has no visible layers to export.")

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

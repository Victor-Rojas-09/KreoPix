from PIL import Image
from core.image.layer import Layer
from services.history.command_base import DocumentCommand


class ReplaceLayerImageCommand(DocumentCommand):
    """Restore layer.image to before/after snapshots.

    The command takes ownership of the snapshots: callers must pass images
    that are not mutated afterwards. Edit flows paint/fill on working copies,
    so undo/redo can assign the stored images directly without extra copies.
    """

    def __init__(self, layer: Layer, image_before: Image.Image, image_after: Image.Image, description: str = "Paint"):
        self._layer = layer
        self._before = image_before
        self._after = image_after
        self._label = description

    @property
    def description(self) -> str:
        """Return description of the layer."""

        return self._label

    def undo(self) -> None:
        """Undo the layer."""

        self._layer.image = self._before
        self._layer.original_image = self._before

    def redo(self) -> None:
        """Redo the layer."""

        self._layer.image = self._after
        self._layer.original_image = self._after

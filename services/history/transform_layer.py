"""Backward-compatible transform command.

Transforms are pixel replacements, so they share the implementation and
memory behaviour of :class:`ReplaceLayerImageCommand`.
"""

from services.history.replace_layer import ReplaceLayerImageCommand


class TransformLayerCommand(ReplaceLayerImageCommand):
    """Record a layer transformation for undo/redo support."""

    def __init__(self, layer, image_before, image_after, description: str = "Transform"):
        super().__init__(layer, image_before, image_after, description=description)

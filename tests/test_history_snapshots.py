"""History commands must reuse immutable snapshots (no hidden copies)."""

from PIL import Image

from core.image.image_format import ImageFormat
from core.image.layer import Layer
from core.state.app_state import AppState
from services.history import (
    AddLayerCommand,
    RemoveLayerCommand,
    ReplaceLayerImageCommand,
)


def _filled(color):
    return Image.new("RGBA", (6, 6), color)


class TestReplaceLayerImageCommand:
    def test_undo_and_redo_reuse_the_stored_snapshots(self):
        layer = Layer(image=_filled((0, 0, 0, 0)))
        before = _filled((0, 0, 0, 0))
        after = _filled((255, 0, 0, 255))

        layer.image = after
        command = ReplaceLayerImageCommand(layer, before, after)

        command.undo()
        assert layer.image is before
        assert layer.original_image is before

        command.redo()
        assert layer.image is after
        assert layer.original_image is after

    def test_repeated_undo_redo_keeps_pixels_stable(self):
        layer = Layer(image=_filled((0, 0, 0, 0)))
        before = _filled((0, 0, 0, 0))
        after = _filled((0, 255, 0, 255))

        command = ReplaceLayerImageCommand(layer, before, after)

        for _ in range(5):
            command.undo()
            assert layer.image.getpixel((0, 0)) == (0, 0, 0, 0)
            command.redo()
            assert layer.image.getpixel((0, 0)) == (0, 255, 0, 255)


class TestLayerStackCommands:
    def _state_and_document(self):
        state = AppState()
        document = ImageFormat(6, 6)
        state.set_format(document)
        return state, document

    def test_add_layer_reuses_the_same_object(self):
        state, document = self._state_and_document()
        added = document.add_layer(name="Extra")
        command = AddLayerCommand(state, document, 1, added)

        command.undo()
        assert added not in document.layers

        command.redo()
        assert document.layers[1] is added

    def test_remove_layer_reuses_the_same_object(self):
        state, document = self._state_and_document()
        removed = document.add_layer(name="Extra")
        document.layers.pop(1)

        command = RemoveLayerCommand(state, 1, removed)

        command.undo()
        assert document.layers[1] is removed

        command.redo()
        assert removed not in document.layers

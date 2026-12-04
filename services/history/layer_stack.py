from core.image.layer import Layer
from core.state.app_state import AppState
from core.image.image_format import ImageFormat
from services.history.command_base import DocumentCommand


class AddLayerCommand(DocumentCommand):
    """Undo removes the added layer at insert_index; redo reinserts it.

    The layer object itself is kept so undo/redo never duplicates its pixels.
    Linear history guarantees edits made after the insertion are undone first.
    """

    def __init__(self, state: AppState, document: ImageFormat, insert_index: int, added_layer: Layer):
        self._state = state
        self._document = document
        self._insert_index = insert_index
        self._layer = added_layer

    @property
    def description(self) -> str:
        """Description of the added layer."""

        return "Add layer"

    def undo(self) -> None:
        """Remove the added layer from the document."""

        layers = self._document.layers

        if 0 <= self._insert_index < len(layers) and layers[self._insert_index] is self._layer:
            layers.pop(self._insert_index)
        elif self._layer in layers:
            layers.remove(self._layer)

        self._state.selected_layer_index = max(0, self._insert_index - 1)

    def redo(self) -> None:
        """Reinsert the same layer object at its original index."""

        if self._layer not in self._document.layers:
            index = min(self._insert_index, len(self._document.layers))
            self._document.layers.insert(index, self._layer)

        self._state.selected_layer_index = self._insert_index


class RemoveLayerCommand(DocumentCommand):
    """Undo reinserts the removed layer; redo removes it again at the same index.

    The original layer object is reused, avoiding a full pixel copy.
    """

    def __init__(self, state: AppState, removed_index: int, removed_layer: Layer):
        self._state = state
        self._index = removed_index
        self._layer = removed_layer

    @property
    def description(self) -> str:
        """Description of the removed layer."""

        return "Remove layer"

    def undo(self) -> None:
        """Reinsert the removed layer at its original index."""

        doc = self._state.current_format

        if not doc:
            return

        if self._layer not in doc.layers:
            index = min(self._index, len(doc.layers))
            doc.layers.insert(index, self._layer)

        self._state.selected_layer_index = self._index

    def redo(self) -> None:
        """Remove the layer again."""

        doc = self._state.current_format

        if not doc:
            return

        if 0 <= self._index < len(doc.layers) and doc.layers[self._index] is self._layer:
            doc.layers.pop(self._index)
        elif self._layer in doc.layers:
            doc.layers.remove(self._layer)

        layers = doc.layers

        if layers:
            self._state.selected_layer_index = max(0, min(self._index, len(layers) - 1))
        else:
            self._state.selected_layer_index = 0


class ReplaceLayerOpacityCommand(DocumentCommand):
    """Undo/redo layer opacity percentage (0–100)."""

    def __init__(self, layer: Layer, opacity_before: int, opacity_after: int):
        self._layer = layer
        self._opacity_before = max(0, min(100, int(opacity_before)))
        self._opacity_after = max(0, min(100, int(opacity_after)))

    @property
    def description(self) -> str:
        """Description of layer opacity."""

        return "Layer opacity"

    def undo(self) -> None:
        """Undo layer opacity percentage."""

        self._layer.opacity = self._opacity_before

    def redo(self) -> None:
        """Redo layer opacity percentage."""

        self._layer.opacity = self._opacity_after


class ReplaceLayerFilterStateCommand(DocumentCommand):
    """Undo/redo filter_id and filter_params on one layer."""

    def __init__(self, layer: Layer, filter_id_before: str, filter_params_before: dict, filter_id_after: str, filter_params_after: dict):

        self._layer = layer
        self._id_before = filter_id_before
        self._params_before = dict(filter_params_before)
        self._id_after = filter_id_after
        self._params_after = dict(filter_params_after)

    @property
    def description(self) -> str:
        """Description of the filter_id."""

        return "Filter"

    def undo(self) -> None:
        """Undo the filter_id."""

        self._layer.filter_id = self._id_before
        self._layer.filter_params = dict(self._params_before)

    def redo(self) -> None:
        """Redo the filter_id."""

        self._layer.filter_id = self._id_after
        self._layer.filter_params = dict(self._params_after)

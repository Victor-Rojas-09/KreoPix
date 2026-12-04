"""Layer stack operations (add, select, remove, opacity, merge)."""

from core.library.blending import BlendService
from services.history import (
    AddLayerCommand,
    RemoveLayerCommand,
    ReplaceLayerOpacityCommand,
)


class LayerController:
    """Coordinates layer operations between AppState and history commands."""

    def __init__(self, context, blend_service: BlendService | None = None):
        self._ctx = context
        self._blend_service = blend_service or BlendService()

    # ==========================================================
    # Layer operations
    # ==========================================================

    def add_new_layer(self, name=None):
        """Add a new layer right above the selected one."""

        document = self._ctx.state.get_format()

        if not document:
            return

        if name is None:
            name = f"Layer {len(document.get_layers())}"

        index = self._ctx.state.selected_layer_index
        insert_at = index + 1
        document.add_layer(name=name, insert_at=insert_at)

        self._ctx.state.set_selected_layer(insert_at)

        added = document.layers[insert_at]
        self._ctx.history.push(
            AddLayerCommand(self._ctx.state, document, insert_at, added)
        )

        self._ctx.refresh_layers()
        self._ctx.refresh_canvas()

    def select_layer(self, index):
        """Select a layer by index."""

        self._ctx.state.set_selected_layer(index)
        self._ctx.refresh_layers()
        self._ctx.refresh_canvas()

    def request_update_layer_opacity(self, layer, opacity: int):
        """Update layer opacity with undo support."""

        if not layer:
            return

        before = layer.opacity
        self._ctx.state.update_layer_opacity(layer, opacity)
        after = layer.opacity

        if before != after:
            self._ctx.history.push(
                ReplaceLayerOpacityCommand(layer, before, after)
            )

    def remove_selected_layer(self):
        """Remove the currently selected layer."""

        layers = self._ctx.state.get_layers()

        if len(layers) <= 1:
            # Keep at least one layer so the document stays renderable.
            return

        index = self._ctx.state.selected_layer_index
        removed_snapshot = layers[index]

        command = RemoveLayerCommand(self._ctx.state, index, removed_snapshot)

        self._ctx.state.remove_selected_layer()
        self._ctx.history.push(command)

        self._ctx.refresh_layers()
        self._ctx.refresh_canvas()

    # ==========================================================
    # Merge
    # ==========================================================

    def request_merge_two_layers(self, use_average: bool = False):
        """Merge the top two visible layers into a new layer."""

        document = self._ctx.state.get_format()

        if not document:
            return

        layers = document.get_layers()
        visible_layers = [layer for layer in layers if layer.visible]

        if len(visible_layers) < 2:
            return

        top = visible_layers[-1]
        below = visible_layers[-2]

        base = below.image.convert("RGBA")
        overlay = top.image.convert("RGBA")

        if use_average:
            merged = self._blend_service.blend_average(base, overlay)
        else:
            merged = self._blend_service.blend(base, overlay)

        top_index = layers.index(top)
        insert_index = top_index + 1

        name = "Merged (Average)" if use_average else "Merged"

        document.add_layer(name=name, insert_at=insert_index)
        new_layer = document.layers[insert_index]
        new_layer.image = merged

        self._ctx.state.set_selected_layer(insert_index)

        self._ctx.history.push(
            AddLayerCommand(self._ctx.state, document, insert_index, new_layer)
        )

        self._ctx.refresh_layers()
        self._ctx.refresh_canvas()

"""Helpers shared by controller components to record undoable edits."""

from services.history import ReplaceLayerImageCommand


def push_layer_pixel_command(history, layer, image_before, image_after, description: str):
    """Record a layer pixel change only when the pixels actually changed."""

    if history is None or layer is None:
        return

    if image_before is image_after:
        return

    if image_before.tobytes() == image_after.tobytes():
        return

    history.push(
        ReplaceLayerImageCommand(layer, image_before, image_after, description=description)
    )

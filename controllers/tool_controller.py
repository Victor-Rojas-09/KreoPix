"""Drawing, selection and viewport tools."""

from PIL import Image

from core.brush.brush_core import BrushPoint
from services.history import ReplaceSelectionMaskCommand
from controllers.history_helpers import push_layer_pixel_command


class ToolController:
    """Handles brush strokes, fill, eyedropper, selection and zoom tools."""

    def __init__(
        self,
        context,
        selection_service,
        fill_service,
        color_picker_service,
        transform_controller=None,
    ):
        self._ctx = context
        self._selection_service = selection_service
        self._fill_service = fill_service
        self._color_picker_service = color_picker_service
        self._transform_controller = transform_controller

    # ==========================================================
    # Brush
    # ==========================================================

    def handle_paint_stroke(self, points):
        """Apply a brush stroke to the selected layer."""

        document = self._ctx.state.get_format()
        if not document:
            return

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        brush = self._ctx.state.get_brush()
        if not brush:
            return

        image_before = layer.image.copy()

        # Paint on a working copy so history snapshots stay immutable and
        # undo/redo never needs to duplicate them again.
        working = layer.image.copy()

        brush_points = [BrushPoint(x=p[0], y=p[1], pressure=1.0) for p in points]

        brush.apply_stroke(
            working,
            brush_points,
            getattr(brush, "brush_color", (0, 0, 0, 255)),
        )

        image_after = self._apply_selection_constraint(image_before, working)
        layer.image = image_after

        stroke_label = "Eraser" if self._ctx.state.get_tool() == "eraser" else "Brush"
        push_layer_pixel_command(
            self._ctx.history, layer, image_before, image_after, stroke_label
        )

        self._ctx.state.notify()
        self._ctx.refresh_canvas()

    def request_update_brush_size(self, size: int):
        """Update brush size."""

        self._ctx.state.update_brush_size(size)

    def request_update_brush_opacity(self, opacity: int):
        """Update the brush opacity."""

        self._ctx.state.update_brush_opacity(opacity)

    def request_update_brush_color(self, color_tuple: tuple):
        """Update the brush color."""

        self._ctx.state.update_brush_color(color_tuple)

    # ==========================================================
    # Tools
    # ==========================================================

    def request_set_tool(self, tool_name: str):
        """Change the active tool, cancelling any floating transform."""

        if (
            self._ctx.state.has_active_transform()
            and tool_name != "transform"
            and self._transform_controller is not None
        ):
            self._transform_controller.cancel_transform()

        self._ctx.state.set_tool(tool_name)

    def request_set_brush_by_preset(self, preset_factory, color=None):
        """Create a brush from a preset and assign it to the state."""

        brush_color = color if color is not None else self._ctx.state.get_color()

        if preset_factory.__name__ == "create_eraser":
            brush = preset_factory()
        else:
            brush = preset_factory(brush_color)

        self._ctx.state.set_brush(brush)

    def activate_tool(self, tool_name: str) -> bool:
        """Shared entry point for menu and keyboard tool activation."""

        if not self._ctx.state.has_format():
            return False

        from core.brush.presets import create_hard_brush, create_eraser

        self.request_set_tool(tool_name)

        if tool_name == "brush":
            self.request_set_brush_by_preset(
                create_hard_brush, self._ctx.state.get_color()
            )
        elif tool_name == "eraser":
            self.request_set_brush_by_preset(create_eraser)

        self._ctx.sync_tools()
        return True

    def handle_eyedropper(self, x, y):
        """Pick a color from the selected layer at the given coordinates."""

        layer = self._ctx.state.get_selected_layer()

        if not layer:
            return None

        color = self._color_picker_service.pick_color(layer, x, y)

        if color:
            self._ctx.state.set_color(color)
            return color

        return None

    def handle_fill(self, x, y):
        """Perform a flood fill on the selected layer."""

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        image = layer.image
        width, height = image.size

        if not (0 <= x < width and 0 <= y < height):
            return

        color = self._ctx.state.get_color()

        image_before = layer.image.copy()
        image_after = self._fill_service.fill_image(layer.image, x, y, color)
        image_after = self._apply_selection_constraint(image_before, image_after)

        layer.image = image_after

        push_layer_pixel_command(
            self._ctx.history, layer, image_before, image_after, "Fill"
        )

        self._ctx.state.notify()
        self._ctx.refresh_canvas()

    # ==========================================================
    # Selection
    # ==========================================================

    def _apply_selection_constraint(self, image_before, image_after):
        """Keep only selected pixels when a selection mask is active."""

        selection_mask = self._ctx.state.get_selection_mask(image_before.size)

        if selection_mask is None:
            return image_after

        return Image.composite(image_after, image_before, selection_mask)

    def _push_selection_mask_command(self, mask_before, mask_after, label: str = "Selection"):
        """Push a selection mask change into history when meaningful."""

        if mask_before is None and mask_after is None:
            return

        if (
            mask_before is not None
            and mask_after is not None
            and mask_before.size == mask_after.size
            and mask_before.tobytes() == mask_after.tobytes()
        ):
            return

        if self._ctx.history is None:
            return

        self._ctx.history.push(
            ReplaceSelectionMaskCommand(self._ctx.state, mask_before, mask_after, label)
        )

    def handle_rect_selection(self, x0, y0, x1, y1):
        """Rectangle selection (geometry-based)."""

        layer = self._ctx.state.get_selected_layer()

        if not layer:
            return

        mask_new = self._selection_service.create_rect_mask(
            layer.image.size, x0, y0, x1, y1
        )

        self._apply_selection_with_toggle(mask_new)

    def handle_magic_wand(self, x, y, tolerance=40):
        """Magic wand selection."""

        layer = self._ctx.state.get_selected_layer()

        if not layer:
            return

        mask_new = self._selection_service.create_magic_wand_mask(
            layer.image, x, y, tolerance=tolerance
        )

        self._apply_selection_with_toggle(mask_new)

    def _apply_selection_with_toggle(self, mask_new):
        """Apply a selection mask, toggling it off when it repeats."""

        if mask_new is None or mask_new.getbbox() is None:
            return

        mask_old = self._ctx.state.selection_mask

        same_mask = (
            mask_old is not None
            and mask_old.size == mask_new.size
            and mask_old.tobytes() == mask_new.tobytes()
        )

        if same_mask:
            self._push_selection_mask_command(mask_old, None, "Clear selection")
            self._ctx.state.set_selection_mask(None)
        else:
            self._push_selection_mask_command(mask_old, mask_new, "Selection")
            self._ctx.state.set_selection_mask(mask_new)

        self._ctx.refresh_canvas()

    def handle_deselect(self):
        """Clear the active selection mask and record it in history."""

        mask_before = self._ctx.state.selection_mask

        if mask_before is None:
            return

        self._push_selection_mask_command(mask_before, None, "Deselect")
        self._ctx.state.set_selection_mask(None)
        self._ctx.refresh_canvas()

    # ==========================================================
    # Zoom tool
    # ==========================================================

    def handle_zoom_to_rect(self, x0, y0, x1, y1):
        """Zoom the viewport to fit the given image rectangle."""

        if not self._ctx.is_editor_screen():
            return

        screen = self._ctx.current_screen()

        if hasattr(screen, "canvas_panel") and hasattr(
            screen.canvas_panel, "zoom_to_image_rect"
        ):
            screen.canvas_panel.zoom_to_image_rect(x0, y0, x1, y1)

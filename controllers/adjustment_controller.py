"""Filters, histogram/curves, color adjustments and threshold stacks."""

from PIL import Image

from controllers.history_helpers import push_layer_pixel_command
from services.history import ReplaceLayerFilterStateCommand


class AdjustmentController:
    """Coordinates image adjustment services with layer state and history."""

    def __init__(
        self,
        context,
        histogram_curve_service,
        color_adjustment_service,
        threshold_stack_service,
    ):
        self._ctx = context
        self._histogram_curve_service = histogram_curve_service
        self._color_adjustment_service = color_adjustment_service
        self._threshold_stack_service = threshold_stack_service

    @property
    def state(self):
        """Expose the active state for dialogs that read it directly."""

        return self._ctx.state

    @staticmethod
    def normalize_value(value, max_value=255):
        """Convert a UI percentage value (0-100) into an internal range."""

        try:
            return int(float(value) * max_value / 100)
        except (ValueError, TypeError):
            return 0

    # ==========================================================
    # Filters
    # ==========================================================

    def request_set_filter(self, filter_id: str):
        """Set the active filter for the selected layer."""

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        before_id = layer.filter_id
        before_params = dict(layer.filter_params or {})

        self._ctx.state.set_layer_filter(filter_id)

        after_id = layer.filter_id
        after_params = dict(layer.filter_params or {})

        if before_id != after_id or before_params != after_params:
            self._ctx.history.push(
                ReplaceLayerFilterStateCommand(
                    layer, before_id, before_params, after_id, after_params
                )
            )

        self._ctx.refresh_canvas()

    def request_update_filter_param(self, param_name: str, value):
        """Update one parameter of the current filter for the selected layer."""

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        before_id = layer.filter_id
        before_params = dict(layer.filter_params or {})

        normalized_value = self.normalize_value(value)

        self._ctx.state.update_layer_filter_param(param_name, normalized_value)

        after_id = layer.filter_id
        after_params = dict(layer.filter_params or {})

        if before_id != after_id or before_params != after_params:
            self._ctx.history.push(
                ReplaceLayerFilterStateCommand(
                    layer, before_id, before_params, after_id, after_params
                )
            )

        self._ctx.refresh_canvas()

    # ==========================================================
    # Histogram & curves
    # ==========================================================

    def get_histogram_for_image(self, image: Image.Image):
        """Return histogram data for a PIL image."""

        return self._histogram_curve_service.get_histogram(image)

    def open_histogram_curves_dialog(self, parent):
        """Open the histogram and curves editor for the selected layer."""

        if not self._ctx.state.get_selected_layer():
            return

        from ui.dialogs.histogram_curves import HistogramCurvesDialog

        HistogramCurvesDialog(parent, self)

    def request_histogram_curve_preview(self, snapshot: Image.Image, points: list):
        """Apply a curve transformation for live preview."""

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        base = snapshot.convert("RGBA")
        out = self._histogram_curve_service.apply_curve(base, points)

        layer.image = out.convert("RGBA")

        self._ctx.state.notify()
        self._ctx.refresh_canvas()

    def request_histogram_curve_commit(self, snapshot: Image.Image, final_image: Image.Image):
        """Commit curve changes to the history system."""

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        before = snapshot.copy().convert("RGBA")
        after = final_image.copy().convert("RGBA")

        push_layer_pixel_command(
            self._ctx.history, layer, before, after, "Curves"
        )

        self._ctx.state.notify()
        self._ctx.refresh_canvas()

    def request_histogram_curve_cancel(self, snapshot: Image.Image):
        """Revert the image to the snapshot taken when the dialog opened."""

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        layer.image = snapshot.copy()
        self._ctx.state.notify()
        self._ctx.refresh_canvas()

    # ==========================================================
    # Color adjustments
    # ==========================================================

    def request_preview_color_adjustments(
        self,
        snapshot,
        brightness_slider: float,
        red_slider: float,
        green_slider: float,
        blue_slider: float,
    ):
        """Apply a live color-adjustment preview."""

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        base = snapshot.convert("RGBA")

        out = self._color_adjustment_service.apply_color_adjustments(
            base,
            brightness_slider,
            red_slider,
            green_slider,
            blue_slider,
        )

        layer.image = out.convert("RGBA")

        self._ctx.state.notify()
        self._ctx.refresh_canvas()

    def request_apply_color_adjustments(self):
        """Commit color-adjustment changes permanently."""

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        before = layer.original_image.copy().convert("RGBA")
        after = layer.image.copy().convert("RGBA")

        push_layer_pixel_command(
            self._ctx.history, layer, before, after, "Color adjust"
        )

        layer.original_image = after.copy()

        self._ctx.state.notify()
        self._ctx.refresh_canvas()

    def request_reset_color_adjustments(self):
        """Reset color adjustments back to the original image state."""

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        layer.image = layer.original_image.copy().convert("RGBA")
        layer.filter_id = "normal"
        layer.filter_params = {}

        self._ctx.state.notify()
        self._ctx.refresh_canvas()

    # ==========================================================
    # Threshold stack
    # ==========================================================

    def open_threshold_settings_dialog(self, parent):
        """Open the threshold stack configuration dialog."""

        if not self._ctx.state.get_selected_layer():
            return

        from ui.dialogs.threshold_settings import ThresholdSettingsDialog

        ThresholdSettingsDialog(parent, self)

    def request_threshold_stack_preview(
        self,
        snapshot: Image.Image,
        active_ids: list[str],
        params_by_id: dict[str, dict],
    ):
        """Apply the threshold filter stack for live preview."""

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        base = snapshot.convert("RGBA")

        out = self._threshold_stack_service.apply_stack(
            base,
            active_ids,
            params_by_id,
        )

        layer.image = out.convert("RGBA")

        self._ctx.state.notify()
        self._ctx.refresh_canvas()

    def request_threshold_stack_commit(self, snapshot: Image.Image, final_image: Image.Image):
        """Commit threshold stack changes to history."""

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        before = snapshot.copy().convert("RGBA")
        after = final_image.copy().convert("RGBA")

        push_layer_pixel_command(
            self._ctx.history, layer, before, after, "Threshold stack"
        )

        layer.original_image = after.copy()

        self._ctx.state.notify()
        self._ctx.refresh_canvas()

    def request_threshold_stack_cancel(self, snapshot: Image.Image):
        """Cancel threshold editing and restore the snapshot state."""

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        layer.image = snapshot.copy().convert("RGBA")

        self._ctx.state.notify()
        self._ctx.refresh_canvas()

"""Floating-transform tool lifecycle."""

from PIL import Image

from controllers.history_helpers import push_layer_pixel_command


class TransformController:
    """Extracts, previews and commits a floating transformed region."""

    def __init__(self, context, transform_service):
        self._ctx = context
        self._transform_service = transform_service

    def start_transform_from_selection(self):
        """Extract the selected region and begin a floating-transform session."""

        if not self._ctx.state.has_selection():
            return

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        selection_mask = self._ctx.state.get_selection_mask(layer.image.size)
        bbox = selection_mask.getbbox()
        if not bbox:
            return

        image_before = layer.image.copy()

        session = self._transform_service.create_session(layer.image, bbox)
        session.layer_snapshot = image_before.copy()

        image_after = self._transform_service.erase_selection(image_before, selection_mask)
        layer.image = image_after

        self._ctx.state.set_transform_params(session)

        push_layer_pixel_command(
            self._ctx.history, layer, image_before, image_after, "Transform start"
        )

        self._ctx.refresh_canvas()

    def get_transform_preview(self):
        """Return a composited PIL image with the floating region applied."""

        if not self._ctx.state.has_active_transform():
            return None

        session = self._ctx.state.transform_session
        document = self._ctx.state.get_format()
        base_image = document.composite()

        if base_image is None:
            base_image = Image.new("RGBA", document.get_size(), (0, 0, 0, 0))

        result_np = self._transform_service.get_preview(session)

        return self._transform_service.composite_on_layer(base_image, session, result_np)

    def update_transform(self, dx: float = 0, dy: float = 0, scale=None, rotation=None):
        """Update session parameters and refresh the preview."""

        self._ctx.state.update_transform(dx, dy, scale, rotation)
        self._ctx.refresh_canvas()

    def apply_transform(self):
        """Commit the floating region onto the active layer."""

        if not self._ctx.state.has_active_transform():
            return

        layer = self._ctx.state.get_selected_layer()
        if not layer:
            return

        session = self._ctx.state.transform_session

        result_np = self._transform_service.apply_final(session)
        transformed_pil = Image.fromarray(result_np).convert("RGBA")

        canvas_size = layer.image.size
        overlay = Image.new("RGBA", canvas_size, (0, 0, 0, 0))

        x = int(session.x)
        y = int(session.y)
        tw, th = transformed_pil.size

        paste_x = max(0, x)
        paste_y = max(0, y)
        src_x = paste_x - x
        src_y = paste_y - y
        clip_w = min(tw - src_x, canvas_size[0] - paste_x)
        clip_h = min(th - src_y, canvas_size[1] - paste_y)

        if clip_w > 0 and clip_h > 0:
            region = transformed_pil.crop((src_x, src_y, src_x + clip_w, src_y + clip_h))
            overlay.paste(region, (paste_x, paste_y))

        image_before = layer.image.copy()
        image_after = Image.alpha_composite(layer.image.convert("RGBA"), overlay)
        layer.image = image_after

        push_layer_pixel_command(
            self._ctx.history, layer, image_before, image_after, "Transform apply"
        )

        self._ctx.state.clear_transform_session()
        self._ctx.state.clear_selection()

        self._ctx.refresh_canvas()

    def cancel_transform(self):
        """Cancel the session and restore the layer without touching history."""

        if not self._ctx.state.has_active_transform():
            return

        layer = self._ctx.state.get_selected_layer()
        session = self._ctx.state.transform_session

        if layer is not None and session is not None and session.layer_snapshot is not None:
            layer.image = session.layer_snapshot.copy()

        self._ctx.state.clear_transform_session()
        self._ctx.refresh_canvas()

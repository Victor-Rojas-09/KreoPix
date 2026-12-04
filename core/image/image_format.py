from PIL import Image
from core.image.layer import Layer
from core.library.blending import BlendService
from core.library.filters.registry import FilterService

MAX_DIMENSION = 10000


class ImageFormat:
    """Editable document with multiple layers."""

    def __init__(self, width=800, height=600, image=None):
        """
        Initialize a new document.
        If an image is provided, create background + image layer.
        Otherwise, create a blank background.
        """
        self.layers = []

        self._filter_service = FilterService()
        self._blend_service = BlendService()
        self._cache_signature = None
        self._cache_image = None
        self._layer_cache = {}

        if image:
            self.width, self.height = self._validate_size(*image.size)

            bg = Image.new("RGBA", image.size, (255, 255, 255, 255))
            self.layers.append(Layer(bg, name="Background"))
            self.layers.append(Layer(image, name="Layer 1"))

        else:
            self.width, self.height = self._validate_size(width, height)

            # Transparent background for blank project
            bg = Image.new("RGBA", (self.width, self.height), (255, 255, 255, 255))
            self.layers.append(Layer(bg, name="Background"))

    @staticmethod
    def _validate_size(width, height) -> tuple[int, int]:
        """Validate canvas dimensions and return them as integers."""

        if isinstance(width, float) and not width.is_integer():
            raise ValueError("Canvas dimensions must be whole numbers.")
        if isinstance(height, float) and not height.is_integer():
            raise ValueError("Canvas dimensions must be whole numbers.")

        try:
            width = int(width)
            height = int(height)
        except (TypeError, ValueError) as exc:
            raise ValueError("Canvas dimensions must be whole numbers.") from exc

        if width <= 0 or height <= 0:
            raise ValueError("Canvas dimensions must be positive.")

        if width > MAX_DIMENSION or height > MAX_DIMENSION:
            raise ValueError(
                f"Canvas dimensions cannot exceed {MAX_DIMENSION} pixels."
            )

        return width, height

    def get_size(self):
        """Return project size (width, height)."""

        if self.layers and self.layers[0].image is not None:
            return self.layers[0].image.size

        return self.width, self.height

    def get_layers(self):
        """Return all layers."""

        return list(self.layers)

    def add_layer(self, name="Layer", insert_at=None):
        """Add a new layer. If insert_at is set, inserts at that index (0 = bottom)."""

        new_layer = Layer(
            Image.new("RGBA", (self.width, self.height), (0, 0, 0, 0)),
            name=name
        )
        if insert_at is None:
            self.layers.append(new_layer)
        else:
            insert_at = max(0, min(int(insert_at), len(self.layers)))
            self.layers.insert(insert_at, new_layer)

        return new_layer

    # ==========================================================
    # Rendering
    # ==========================================================

    @staticmethod
    def _freeze_params(params) -> tuple:
        """Return a hashable representation of filter parameters."""

        if not params:
            return ()

        try:
            return tuple(sorted((str(key), repr(value)) for key, value in params.items()))
        except Exception:
            return (repr(params),)

    def _signature(self) -> tuple:
        """Rendering signature: changes whenever visible pixels/state change."""

        return tuple(
            (
                layer.image,
                layer.revision,
                layer.visible,
                layer.opacity,
                layer.filter_id,
                self._freeze_params(layer.filter_params),
            )
            for layer in self.layers
        )

    def _render_layer(self, layer: Layer, filter_service: FilterService):
        """Return the filtered, opacity-adjusted layer, cached by layer state."""

        key = (
            layer.image,
            layer.revision,
            layer.filter_id,
            self._freeze_params(layer.filter_params),
            layer.opacity,
        )

        cached = self._layer_cache.get(id(layer))

        if cached is not None and cached[0] is layer and cached[1] == key:
            return cached[2]

        filtered_image = filter_service.apply(
            layer.image,
            layer.filter_id,
            layer.filter_params
        )

        final_layer_image = layer.get_image_with_opacity(filtered_image)

        self._layer_cache[id(layer)] = (layer, key, final_layer_image)

        return final_layer_image

    def _prune_layer_cache(self) -> None:
        """Drop cache entries for layers that are no longer in the document."""

        current_ids = {id(layer) for layer in self.layers}

        for cached_id in [key for key in self._layer_cache if key not in current_ids]:
            del self._layer_cache[cached_id]

    def composite(self, blend_service=None, filter_service=None):
        """Render the final image by compositing all visible layers.

        Results are cached by layer identity/revision and filter state, so
        repeated refreshes (tab switches, panning, selection overlays) do not
        recompose the document. The returned image must be treated as read-only.
        """

        caching = blend_service is None and filter_service is None

        if blend_service is None:
            blend_service = self._blend_service
        if filter_service is None:
            filter_service = self._filter_service

        signature = None

        if caching:
            signature = self._signature()

            if signature == self._cache_signature:
                return self._cache_image

            self._prune_layer_cache()

        base_image = None

        for layer in self.layers:
            if not layer.visible:
                continue

            if layer.image is None:
                continue

            if caching:
                final_layer_image = self._render_layer(layer, filter_service)
            else:
                filtered_image = filter_service.apply(
                    layer.image,
                    layer.filter_id,
                    layer.filter_params
                )
                final_layer_image = layer.get_image_with_opacity(filtered_image)

            if final_layer_image is None:
                continue

            if base_image is None:
                base_image = final_layer_image
            else:
                base_image = blend_service.blend(base_image, final_layer_image)

        if caching:
            self._cache_signature = signature
            self._cache_image = base_image

        return base_image

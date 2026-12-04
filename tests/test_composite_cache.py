"""Composition caching and invalidation."""

from PIL import Image

from core.image.image_format import ImageFormat


class CountingFilterService:
    def __init__(self):
        self.calls = 0

    def apply(self, image, filter_id, params=None):
        self.calls += 1
        return image.copy()


class TestCompositeCache:
    def _document_with_two_layers(self):
        document = ImageFormat(8, 8)
        document.add_layer(name="Top")
        document.layers[1].image.putpixel((1, 1), (255, 0, 0, 255))
        return document

    def test_repeated_composite_returns_cached_image(self):
        document = self._document_with_two_layers()

        first = document.composite()
        second = document.composite()

        assert first is second

    def test_image_assignment_invalidates_cache(self):
        document = self._document_with_two_layers()
        first = document.composite()

        document.layers[1].image = Image.new("RGBA", (8, 8), (0, 0, 255, 255))
        second = document.composite()

        assert second is not first
        assert second.getpixel((0, 0)) == (0, 0, 255, 255)

    def test_touch_invalidates_cache_after_in_place_edit(self):
        document = self._document_with_two_layers()
        first = document.composite()

        document.layers[1].image.putpixel((2, 2), (0, 255, 0, 255))
        document.layers[1].touch()
        second = document.composite()

        assert second is not first
        assert second.getpixel((2, 2)) == (0, 255, 0, 255)

    def test_opacity_visibility_and_filter_invalidate(self):
        document = self._document_with_two_layers()

        document.composite()
        document.layers[1].opacity = 20
        after_opacity = document.composite()

        document.layers[1].visible = False
        after_visibility = document.composite()

        document.layers[1].visible = True
        document.layers[1].filter_id = "invert"
        after_filter = document.composite()

        assert after_opacity is not after_visibility
        assert after_filter is not after_visibility

    def test_unchanged_layers_are_not_refiltered(self):
        document = self._document_with_two_layers()
        counter = CountingFilterService()
        document._filter_service = counter

        document.composite()
        assert counter.calls == 2

        document.composite()
        assert counter.calls == 2

        # Changing the top layer re-renders it but reuses the bottom one.
        document.layers[1].opacity = 30
        document.composite()
        assert counter.calls == 3

        # Hiding/shown layers reuse the per-layer cache when their state matches.
        document.layers[0].visible = False
        document.composite()
        assert counter.calls == 3

        document.layers[0].visible = True
        document.composite()
        assert counter.calls == 3

    def test_all_hidden_returns_none_and_recovers(self):
        document = ImageFormat(4, 4)

        for layer in document.layers:
            layer.visible = False

        assert document.composite() is None

        document.layers[0].visible = True
        assert document.composite() is not None

from PIL import Image


class Layer:
    """Represents a single image layer."""

    def __init__(self, image=None, name="Layer", width=800, height=600, opacity=100):
        if image is None:
            image = Image.new("RGBA", (width, height), (0, 0, 0, 0))

        image = image.convert("RGBA")
        self._image = None
        self._revision = 0
        self.original_image = image.copy()
        self.image = image.copy()
        self.name = name
        self.visible = True
        self.opacity = opacity
        self.filter_id = "normal"
        self.filter_params = {}

    @property
    def image(self):
        """Return the current pixel buffer."""

        return self._image

    @image.setter
    def image(self, value):
        """Assign a pixel buffer and bump the rendering revision."""

        self._image = value
        self._revision += 1

    @property
    def revision(self) -> int:
        """Monotonic counter used by the document render cache."""

        return self._revision

    def touch(self) -> None:
        """Mark in-place pixel changes so caches are invalidated."""

        self._revision += 1

    def get_image_with_opacity(self, image=None):
        """Return a copy of the layer image adjusted for opacity."""

        img = image if image else self.image

        if img is None:
            return None

        if img.mode != "RGBA":
            img = img.convert("RGBA")

        if self.opacity == 100:
            return img.copy()

        r, g, b, a = img.split()
        factor = self.opacity / 100.0
        a = a.point(lambda p: int(p * factor))

        return Image.merge("RGBA", (r, g, b, a))

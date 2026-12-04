from collections import deque

from PIL import Image


class FillService:
    """Performs a flood fill on an image layer."""

    def fill(self, layer, x, y, new_color):
        """Flood fill the layer, replacing its image with the result.

        Kept for callers that want the service to own the assignment; the
        controller uses :meth:`fill_image` to keep editing flows non-mutating.
        """

        if layer is None or layer.image is None:
            return layer.image

        result = self.fill_image(layer.image, x, y, new_color)
        layer.image = result
        return result

    def fill_image(self, image: Image.Image, x, y, new_color) -> Image.Image:
        """Return a filled copy of *image* (the input is never mutated)."""

        if image is None:
            return image

        if image.mode == "RGBA":
            result = image.copy()
        else:
            result = image.convert("RGBA")

        width, height = result.size

        if not (0 <= x < width and 0 <= y < height):
            return result

        if isinstance(new_color, (list, tuple)):
            if len(new_color) >= 4:
                fill_rgba = tuple(int(c) for c in new_color[:4])
            else:
                fill_rgba = tuple(int(c) for c in new_color[:3]) + (255,)
        else:
            return result

        target_color = result.getpixel((x, y))
        if target_color == fill_rgba:
            return result

        queue = deque([(x, y)])

        while queue:
            cx, cy = queue.popleft()

            if not (0 <= cx < width and 0 <= cy < height):
                continue

            if result.getpixel((cx, cy)) != target_color:
                continue

            result.putpixel((cx, cy), fill_rgba)

            queue.extend([
                (cx + 1, cy),
                (cx - 1, cy),
                (cx, cy + 1),
                (cx, cy - 1),
            ])

        return result

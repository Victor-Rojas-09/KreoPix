"""Editable project format (``.kpix``).

A project is a ZIP archive containing:

- ``manifest.json``: document size, layer order and layer metadata.
- ``layers/NNN.png``: editable pixels for each layer.
- ``layers/NNN_original.png``: baseline copy used by color adjustments.

The format keeps every layer editable instead of flattening the document,
which the previous "save" behaviour did.
"""

from __future__ import annotations

import io
import json
import os
import tempfile
import zipfile
from pathlib import Path

from PIL import Image

from core.image.image_format import ImageFormat, MAX_DIMENSION
from core.image.layer import Layer

FORMAT_NAME = "kreopix-project"
FORMAT_VERSION = 1
MANIFEST_NAME = "manifest.json"
PROJECT_EXTENSION = ".kpix"


class ProjectFormatError(Exception):
    """Raised when a project file cannot be read or written."""


def _write_png(archive: zipfile.ZipFile, name: str, image: Image.Image | None) -> None:
    """Serialize a PIL image as PNG inside the archive."""

    if image is None:
        raise ProjectFormatError(f"Layer image is missing ({name}).")

    buffer = io.BytesIO()
    image.convert("RGBA").save(buffer, format="PNG")
    archive.writestr(name, buffer.getvalue())


def _read_png(archive: zipfile.ZipFile, name: str) -> Image.Image:
    """Read an RGBA image from the archive."""

    try:
        data = archive.read(name)
    except KeyError as exc:
        raise ProjectFormatError(f"Missing layer image in project: {name}") from exc

    try:
        with Image.open(io.BytesIO(data)) as image:
            return image.convert("RGBA").copy()
    except Exception as exc:
        raise ProjectFormatError(f"Invalid layer image in project: {name}") from exc


def _build_manifest(document: ImageFormat) -> dict:
    layers = []

    for index, layer in enumerate(document.layers):
        layers.append(
            {
                "name": layer.name,
                "visible": bool(layer.visible),
                "opacity": int(layer.opacity),
                "filter_id": layer.filter_id or "normal",
                "filter_params": dict(layer.filter_params or {}),
                "image": f"layers/{index:03d}.png",
                "original_image": f"layers/{index:03d}_original.png",
            }
        )

    return {
        "format": FORMAT_NAME,
        "version": FORMAT_VERSION,
        "width": int(document.width),
        "height": int(document.height),
        "layers": layers,
    }


def save_project(document: ImageFormat | None, path) -> str:
    """Write *document* as an editable project archive."""

    if document is None:
        raise ProjectFormatError("No document to save.")

    if not document.layers:
        raise ProjectFormatError("The document has no layers to save.")

    target = Path(path)
    if not target.name:
        raise ProjectFormatError("No file path was provided.")

    target.parent.mkdir(parents=True, exist_ok=True)
    manifest = _build_manifest(document)

    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f"{target.name}.", suffix=".tmp", dir=str(target.parent)
    )
    os.close(descriptor)

    try:
        with zipfile.ZipFile(temporary_name, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(MANIFEST_NAME, json.dumps(manifest, indent=2))

            for index, layer in enumerate(document.layers):
                _write_png(archive, f"layers/{index:03d}.png", layer.image)
                _write_png(
                    archive,
                    f"layers/{index:03d}_original.png",
                    layer.original_image,
                )

        os.replace(temporary_name, target)
    except ProjectFormatError:
        _safe_unlink(temporary_name)
        raise
    except Exception as exc:
        _safe_unlink(temporary_name)
        raise ProjectFormatError(
            f"The project could not be saved:\n{target}\n\n{exc}"
        ) from exc

    return str(target)


def load_project(path) -> ImageFormat:
    """Read an editable project archive into an :class:`ImageFormat`."""

    try:
        with zipfile.ZipFile(path, "r") as archive:
            try:
                manifest = json.loads(archive.read(MANIFEST_NAME).decode("utf-8"))
            except KeyError as exc:
                raise ProjectFormatError(
                    "This file is not a KreoPix project (missing manifest)."
                ) from exc
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ProjectFormatError(
                    "The project manifest is corrupted."
                ) from exc

            width, height = _validate_manifest(manifest)
            document = ImageFormat(width, height)
            document.layers = _load_layers(archive, manifest, width, height)

            return document
    except ProjectFormatError:
        raise
    except (zipfile.BadZipFile, OSError) as exc:
        raise ProjectFormatError(
            f"The project could not be opened:\n{path}\n\n{exc}"
        ) from exc


def _validate_manifest(manifest) -> tuple[int, int]:
    """Validate the manifest envelope and return the canvas size."""

    if not isinstance(manifest, dict):
        raise ProjectFormatError("The project manifest is invalid.")

    if manifest.get("format") != FORMAT_NAME:
        raise ProjectFormatError("This file is not a KreoPix project.")

    try:
        version = int(manifest.get("version", 0))
    except (TypeError, ValueError):
        version = 0

    if version != FORMAT_VERSION:
        raise ProjectFormatError(
            f"Unsupported project version: {manifest.get('version')}"
        )

    try:
        width = int(manifest["width"])
        height = int(manifest["height"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ProjectFormatError("The project canvas size is invalid.") from exc

    if width <= 0 or height <= 0:
        raise ProjectFormatError("The project canvas size is invalid.")

    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise ProjectFormatError(
            f"The project canvas exceeds the maximum supported size "
            f"({MAX_DIMENSION} px)."
        )

    entries = manifest.get("layers")
    if not isinstance(entries, list) or not entries:
        raise ProjectFormatError("The project does not contain any layers.")

    return width, height


def _load_layers(archive: zipfile.ZipFile, manifest: dict, width: int, height: int) -> list[Layer]:
    """Rebuild layers from the manifest, preserving metadata and editability."""

    layers = []
    expected_size = (width, height)

    for entry in manifest["layers"]:
        if not isinstance(entry, dict):
            raise ProjectFormatError("The project contains an invalid layer entry.")

        image_name = entry.get("image")
        if not isinstance(image_name, str) or not image_name:
            raise ProjectFormatError("The project contains a layer without an image.")

        image = _read_png(archive, image_name)

        if image.size != expected_size:
            raise ProjectFormatError(
                f"Layer size {image.size} does not match the project size "
                f"{expected_size}."
            )

        try:
            opacity = int(entry.get("opacity", 100))
        except (TypeError, ValueError):
            opacity = 100

        layer = Layer(
            image=image,
            name=str(entry.get("name") or "Layer"),
            opacity=max(0, min(100, opacity)),
        )
        layer.visible = bool(entry.get("visible", True))
        layer.filter_id = str(entry.get("filter_id") or "normal")

        params = entry.get("filter_params")
        layer.filter_params = params if isinstance(params, dict) else {}

        original_name = entry.get("original_image")
        if isinstance(original_name, str) and original_name:
            original = _read_png(archive, original_name)
            if original.size == expected_size:
                layer.original_image = original

        layers.append(layer)

    return layers


def _safe_unlink(path: str) -> None:
    """Remove a temporary file, ignoring filesystem errors."""

    try:
        os.unlink(path)
    except OSError:
        pass

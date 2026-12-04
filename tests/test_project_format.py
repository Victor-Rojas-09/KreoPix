"""Editable .kpix round-trip and file-service robustness."""

import json
import os
import zipfile

import pytest
from PIL import Image

from core.image.image_format import ImageFormat
from services.files.file_service import FileService, FileServiceError


def _sample_document() -> ImageFormat:
    document = ImageFormat(24, 16)
    document.add_layer(name="Paint")

    top = document.layers[1]
    top.image.putpixel((2, 3), (10, 20, 30, 255))
    top.original_image = Image.new("RGBA", (24, 16), (1, 1, 1, 255))
    top.opacity = 45
    top.filter_id = "invert"
    top.filter_params = {"value": 7}
    top.visible = False

    return document


class TestProjectRoundTrip:
    def test_save_and_load_preserves_editable_layers(self, tmp_path):
        service = FileService()
        document = _sample_document()
        path = tmp_path / "demo.kpix"

        saved = service.save_project(document, str(path))
        assert saved == str(path)
        assert path.exists() and path.stat().st_size > 0

        loaded = service.open_from_path(str(path))

        assert loaded.get_size() == (24, 16)
        assert len(loaded.layers) == 2

        top = loaded.layers[1]
        assert top.name == "Paint"
        assert top.image.getpixel((2, 3)) == (10, 20, 30, 255)
        assert top.original_image.getpixel((0, 0)) == (1, 1, 1, 255)
        assert top.opacity == 45
        assert top.filter_id == "invert"
        assert top.filter_params == {"value": 7}
        assert top.visible is False

    def test_manifest_is_json_with_layer_order(self, tmp_path):
        service = FileService()
        path = tmp_path / "demo.kpix"
        service.save_project(_sample_document(), str(path))

        with zipfile.ZipFile(path) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            assert manifest["format"] == "kreopix-project"
            assert manifest["version"] == 1
            assert [layer["name"] for layer in manifest["layers"]] == ["Background", "Paint"]
            assert archive.read("layers/000.png")
            assert archive.read("layers/001_original.png")

    def test_export_jpeg_from_rgba_document(self, tmp_path):
        service = FileService()
        document = _sample_document()
        path = tmp_path / "flat.jpg"

        service.export_image(document, str(path))

        with Image.open(path) as exported:
            assert exported.mode == "RGB"
            assert exported.size == (24, 16)


class TestProjectErrors:
    def test_missing_file(self, tmp_path):
        service = FileService()

        with pytest.raises(FileServiceError):
            service.open_from_path(str(tmp_path / "nope.kpix"))

    def test_corrupt_archive(self, tmp_path):
        path = tmp_path / "broken.kpix"
        path.write_text("not a zip", encoding="utf-8")

        with pytest.raises(FileServiceError):
            FileService().open_from_path(str(path))

    def test_archive_without_manifest(self, tmp_path):
        path = tmp_path / "nomanifest.kpix"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("layers/000.png", b"data")

        with pytest.raises(FileServiceError):
            FileService().open_from_path(str(path))

    def test_unsupported_project_version(self, tmp_path):
        path = tmp_path / "old.kpix"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr(
                "manifest.json",
                json.dumps(
                    {
                        "format": "kreopix-project",
                        "version": 99,
                        "width": 8,
                        "height": 8,
                        "layers": [{"image": "layers/000.png"}],
                    }
                ),
            )

        with pytest.raises(FileServiceError):
            FileService().open_from_path(str(path))

    def test_project_requires_extension(self, tmp_path):
        service = FileService()

        with pytest.raises(FileServiceError):
            service.save_project(_sample_document(), str(tmp_path / "demo.png"))

    def test_export_rejects_unknown_extension(self, tmp_path):
        service = FileService()

        with pytest.raises(FileServiceError):
            service.export_image(_sample_document(), str(tmp_path / "demo.tiff"))


class TestImageOpenValidation:
    def test_corrupt_image_raises(self, tmp_path):
        path = tmp_path / "bad.png"
        path.write_text("not an image", encoding="utf-8")

        with pytest.raises(FileServiceError):
            FileService().open_from_path(str(path))

    def test_valid_image_opens_as_document(self, tmp_path):
        path = tmp_path / "ok.png"
        Image.new("RGB", (12, 9), (200, 10, 10)).save(path)

        document = FileService().open_from_path(str(path))

        assert document.get_size() == (12, 9)
        assert len(document.layers) == 2

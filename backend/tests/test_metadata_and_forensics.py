from PIL import Image
from PIL.PngImagePlugin import PngInfo

from app.services.metadata_service import ImageMetadataService


def test_metadata_extracts_exif_and_ela(tmp_path):
    img_path = tmp_path / "camera_sample.jpg"
    img = Image.new("RGB", (200, 150), color=(40, 120, 200))
    exif = Image.Exif()
    exif[0x010F] = "Canon"
    exif[0x0110] = "EOS R5"
    exif[0x0131] = "Adobe Photoshop 25.0"
    exif[0x0132] = "2025:02:10 14:30:00"
    img.save(img_path, format="JPEG", exif=exif)

    service = ImageMetadataService()
    result = service.analyze(str(img_path))

    assert result["exif_present"] is True
    assert result["camera_make"] == "Canon"
    assert result["camera_model"] == "EOS R5"
    assert "Photoshop" in (result["software_used"] or "")
    assert result["ela_score"] is not None
    assert any("editing software" in inc.lower() for inc in result["inconsistencies"])


def test_metadata_detects_ai_png_chunk(tmp_path):
    img_path = tmp_path / "synthetic_sample.png"
    img = Image.new("RGB", (128, 128), color=(15, 25, 45))
    pnginfo = PngInfo()
    pnginfo.add_text("parameters", "futuristic city skyline, Steps: 25, Sampler: Euler a, Model: Stable Diffusion XL")
    img.save(img_path, format="PNG", pnginfo=pnginfo)

    service = ImageMetadataService()
    result = service.analyze(str(img_path))

    assert any("AI generation software signature" in inc for inc in result["inconsistencies"])

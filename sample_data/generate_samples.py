"""Generate local sample image test files (EXIF camera photo, stripped photo, and AI-tagged PNG)."""
from pathlib import Path
from PIL import Image, ImageDraw
from PIL.PngImagePlugin import PngInfo


OUT_DIR = Path(__file__).resolve().parent


def main() -> None:
    # 1. Sample JPEG with camera EXIF & GPS tags
    img1 = Image.new("RGB", (640, 400), color=(18, 42, 74))
    draw1 = ImageDraw.Draw(img1)
    draw1.rectangle([40, 220, 600, 360], fill=(35, 85, 130))
    draw1.text((55, 60), "Digital Detective Sample: Camera EXIF Image", fill=(220, 240, 255))
    exif = Image.Exif()
    exif[0x010F] = "Canon"
    exif[0x0110] = "EOS R6"
    exif[0x0132] = "2024:09:18 11:22:30"
    img1.save(OUT_DIR / "sample_camera_exif.jpg", format="JPEG", exif=exif)

    # 2. Sample PNG with AI generator chunk
    img2 = Image.new("RGB", (512, 512), color=(24, 16, 48))
    draw2 = ImageDraw.Draw(img2)
    draw2.ellipse([120, 120, 392, 392], outline=(56, 189, 248), width=4)
    draw2.text((135, 245), "AI Metadata Sample (SDXL)", fill=(186, 230, 253))
    pnginfo = PngInfo()
    pnginfo.add_text("parameters", "cyberpunk skyline, Steps: 30, Sampler: DPM++ 2M, Model: Stable Diffusion XL")
    img2.save(OUT_DIR / "sample_ai_metadata.png", format="PNG", pnginfo=pnginfo)

    # 3. Stripped social-media style JPEG
    img3 = Image.new("RGB", (640, 400), color=(15, 23, 42))
    draw3 = ImageDraw.Draw(img3)
    draw3.text((60, 180), "Digital Detective Sample: Stripped EXIF Image", fill=(148, 163, 184))
    img3.save(OUT_DIR / "sample_stripped_exif.jpg", format="JPEG")
    print("Generated sample test images in:", OUT_DIR)


if __name__ == "__main__":
    main()

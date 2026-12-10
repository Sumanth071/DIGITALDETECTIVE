from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from PIL import Image, ImageChops, ImageStat, ExifTags


KNOWN_EDITING_SOFTWARE = (
    "photoshop",
    "gimp",
    "lightroom",
    "affinity",
    "canva",
    "pixlr",
    "snapseed",
    "picsart",
    "corel",
)

KNOWN_AI_GENERATORS = (
    "midjourney",
    "dall-e",
    "dalle",
    "stable diffusion",
    "automatic1111",
    "comfyui",
    "invokeai",
    "novelai",
    "firefly",
    "ideogram",
    "flux",
    "bing image creator",
    "leonardo.ai",
)

COMMON_SCREENSHOT_DIMENSIONS = {
    (1920, 1080),
    (1080, 1920),
    (1280, 720),
    (720, 1280),
    (2560, 1440),
    (1170, 2532),
    (1179, 2556),
    (1290, 2796),
    (1080, 2400),
    (1080, 2340),
    (1440, 3200),
}


def _rational_to_float(value: Any) -> Optional[float]:
    try:
        if isinstance(value, tuple) and len(value) == 2 and value[1]:
            return float(value[0]) / float(value[1])
        return float(value)
    except Exception:
        return None


def _dms_to_decimal(dms: Any, ref: Optional[str]) -> Optional[float]:
    try:
        if not dms or len(dms) < 3:
            return None
        deg = _rational_to_float(dms[0])
        minutes = _rational_to_float(dms[1])
        seconds = _rational_to_float(dms[2])
        if deg is None or minutes is None or seconds is None:
            return None
        decimal = deg + (minutes / 60.0) + (seconds / 3600.0)
        if ref in ("S", "W", b"S", b"W"):
            decimal = -decimal
        return round(decimal, 6)
    except Exception:
        return None


def _safe_str(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, bytes):
        try:
            return value.decode("utf-8", errors="replace").strip("\x00 ").strip()
        except Exception:
            return repr(value)
    return str(value).strip("\x00 ").strip()


def compute_dhash(image: Image.Image, hash_size: int = 8) -> str:
    """Compute a 64-bit difference hash (dHash) hex string for perceptual matching."""
    resized = image.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    pixels = list(resized.get_flattened_data() if hasattr(resized, "get_flattened_data") else resized.getdata())
    bits = []
    for row in range(hash_size):
        row_start = row * (hash_size + 1)
        for col in range(hash_size):
            bits.append("1" if pixels[row_start + col] > pixels[row_start + col + 1] else "0")
    return f"{int(''.join(bits), 2):016x}"


def compute_ahash(image: Image.Image, hash_size: int = 8) -> str:
    """Compute a 64-bit average hash (aHash) hex string."""
    resized = image.convert("L").resize((hash_size, hash_size), Image.Resampling.LANCZOS)
    pixels = list(resized.get_flattened_data() if hasattr(resized, "get_flattened_data") else resized.getdata())
    avg = sum(pixels) / max(1, len(pixels))
    bits = ["1" if p >= avg else "0" for p in pixels]
    return f"{int(''.join(bits), 2):016x}"


def hamming_distance_hex(h1: str, h2: str) -> int:
    try:
        return (int(h1, 16) ^ int(h2, 16)).bit_count()
    except Exception:
        return 64


def compute_ela_details(image: Image.Image, quality: int = 90) -> Tuple[Optional[float], Optional[float]]:
    """
    Compute normalized Error Level Analysis (ELA) residual score (0-100)
    and spatial anomaly ratio (max 8x8 block residual / median block residual).
    """
    try:
        rgb = image.convert("RGB")
        buffer = BytesIO()
        rgb.save(buffer, format="JPEG", quality=quality)
        buffer.seek(0)
        recompressed = Image.open(buffer).convert("RGB")
        diff = ImageChops.difference(rgb, recompressed)
        stat = ImageStat.Stat(diff)
        mean_diff = sum(stat.mean) / 3.0
        score = min(100.0, round(mean_diff * 4.0, 2))

        # Spatial 6x6 grid ELA consistency check to spot localized edits/splicing
        w, h = diff.size
        block_means: List[float] = []
        if w >= 48 and h >= 48:
            bw, bh = w // 6, h // 6
            for gy in range(6):
                for gx in range(6):
                    crop = diff.crop((gx * bw, gy * bh, (gx + 1) * bw, (gy + 1) * bh))
                    c_stat = ImageStat.Stat(crop)
                    block_means.append(sum(c_stat.mean) / 3.0)
            block_means.sort()
            median_val = block_means[len(block_means) // 2]
            max_val = block_means[-1]
            spatial_ratio = round(max_val / max(0.35, median_val), 2)
        else:
            spatial_ratio = 1.0

        return score, spatial_ratio
    except Exception:
        return None, None


def compute_ela_score(image: Image.Image, quality: int = 90) -> Optional[float]:
    score, _ = compute_ela_details(image, quality=quality)
    return score


class ImageMetadataService:
    """Real local EXIF, PNG chunk, XMP/C2PA, perceptual hash, and spatial ELA forensic extractor."""

    def analyze(self, file_path: str) -> Dict[str, Any]:
        path = Path(file_path)
        inconsistencies: List[str] = []
        raw_exif: Dict[str, Any] = {}
        notes: List[str] = []

        raw_file_bytes = path.read_bytes()
        lower_bytes_snippet = raw_file_bytes[:16384].lower()
        c2pa_present = (
            b"c2pa" in lower_bytes_snippet
            or b"jumbf" in lower_bytes_snippet
            or b"contentcredentials" in raw_file_bytes[:65536].lower()
        )

        with Image.open(path) as img:
            width, height = img.size
            img_format = img.format or path.suffix.lstrip(".").upper()
            info_dict = dict(img.info or {})

            # Compute perceptual hashes & basic visual photometry
            dhash = compute_dhash(img)
            ahash = compute_ahash(img)
            rgb_stat = ImageStat.Stat(img.convert("RGB"))
            mean_brightness = round(sum(rgb_stat.mean) / 3.0, 2)
            hsv_stat = ImageStat.Stat(img.convert("HSV"))
            saturation_mean = round(hsv_stat.mean[1], 2)

            # Inspect PNG/WEBP text chunks (often carry Stable Diffusion / ComfyUI / XMP metadata)
            for k, v in info_dict.items():
                if k.lower() in ("icc_profile",):
                    raw_exif[k] = f"<{len(v)} bytes ICC profile>" if isinstance(v, (bytes, bytearray)) else "present"
                else:
                    s_val = _safe_str(v)
                    if s_val:
                        raw_exif[f"chunk:{k}"] = s_val[:500]

            exif_obj = img.getexif()
            exif_present = bool(exif_obj and len(exif_obj) > 0)

            camera_make: Optional[str] = None
            camera_model: Optional[str] = None
            software_used: Optional[str] = None
            captured_at: Optional[str] = None
            date_original: Optional[str] = None
            date_digitized: Optional[str] = None
            date_modified: Optional[str] = None
            timezone_offset: Optional[str] = None
            gps_lat: Optional[float] = None
            gps_lon: Optional[float] = None
            gps_alt: Optional[float] = None

            if exif_present:
                for tag_id, val in exif_obj.items():
                    tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                    if tag_name == "GPSInfo":
                        continue
                    str_val = _safe_str(val)
                    if str_val:
                        raw_exif[tag_name] = str_val[:300]

                    if tag_name == "Make":
                        camera_make = str_val
                    elif tag_name == "Model":
                        camera_model = str_val
                    elif tag_name == "Software":
                        software_used = str_val
                    elif tag_name == "DateTime":
                        date_modified = str_val

                # Read Exif IFD (0x8769) for DateTimeOriginal / DateTimeDigitized / OffsetTime
                try:
                    exif_ifd = exif_obj.get_ifd(0x8769)
                    for sub_id, sub_val in exif_ifd.items():
                        sub_name = ExifTags.TAGS.get(sub_id, str(sub_id))
                        sub_str = _safe_str(sub_val)
                        if sub_str:
                            raw_exif[sub_name] = sub_str[:300]
                        if sub_name == "DateTimeOriginal":
                            date_original = sub_str
                        elif sub_name == "DateTimeDigitized":
                            date_digitized = sub_str
                        elif sub_name in ("OffsetTimeOriginal", "OffsetTime"):
                            timezone_offset = sub_str
                except Exception:
                    pass

                captured_at = date_original or date_digitized or date_modified

                # Read GPS IFD (0x8825)
                try:
                    gps_ifd = exif_obj.get_ifd(0x8825)
                    if gps_ifd:
                        gps_named = {
                            ExifTags.GPSTAGS.get(k, str(k)): v for k, v in gps_ifd.items()
                        }
                        gps_lat = _dms_to_decimal(
                            gps_named.get("GPSLatitude"),
                            _safe_str(gps_named.get("GPSLatitudeRef")),
                        )
                        gps_lon = _dms_to_decimal(
                            gps_named.get("GPSLongitude"),
                            _safe_str(gps_named.get("GPSLongitudeRef")),
                        )
                        if gps_named.get("GPSAltitude") is not None:
                            alt_val = _rational_to_float(gps_named.get("GPSAltitude"))
                            if alt_val is not None:
                                gps_alt = round(alt_val, 2)
                        if gps_lat is not None and gps_lon is not None:
                            raw_exif["GPSCoordinates"] = f"{gps_lat}, {gps_lon}"
                except Exception:
                    pass

            raw_exif["PerceptualHash_dHash"] = dhash
            raw_exif["MeanBrightness"] = mean_brightness
            if c2pa_present:
                raw_exif["C2PA_ContentCredentials"] = "Detected in binary header"

            # Check inconsistencies & forensic hints
            combined_meta_text = " ".join(
                str(v).lower() for v in raw_exif.values() if v is not None
            )

            for ai_tool in KNOWN_AI_GENERATORS:
                if ai_tool in combined_meta_text:
                    inconsistencies.append(
                        f"Metadata contains AI generation software signature ('{ai_tool}')."
                    )

            if software_used:
                sw_lower = software_used.lower()
                if any(ed in sw_lower for ed in KNOWN_EDITING_SOFTWARE):
                    inconsistencies.append(
                        f"Image was processed or exported using editing software: {software_used}."
                    )

            if date_original and date_modified and date_original != date_modified:
                inconsistencies.append(
                    f"Capture timestamp ({date_original}) differs from file modification timestamp ({date_modified})."
                )

            if exif_present and not camera_make and not camera_model:
                inconsistencies.append(
                    "EXIF block is present, but camera Make and Model tags are absent (possible partial stripping or software export)."
                )

            is_screenshot_dims = (width, height) in COMMON_SCREENSHOT_DIMENSIONS and not exif_present
            if is_screenshot_dims:
                notes.append(
                    f"Dimensions ({width}x{height}) without camera EXIF match a common device screenshot or social-media re-export."
                )

            if not exif_present:
                notes.append(
                    "No camera EXIF metadata was found inside this file. Social media platforms, messaging apps, screenshots, and AI tools often remove camera tags—so missing tags alone do not prove an image is fake."
                )
            else:
                notes.append(
                    f"Extracted {len(raw_exif)} metadata entries from {img_format} file ({width}x{height})."
                )

            if c2pa_present:
                notes.append("C2PA / Content Credentials provenance container marker detected.")

            if gps_lat is not None and gps_lon is not None:
                notes.append(
                    f"Embedded GPS coordinates detected ({gps_lat}, {gps_lon}). Note: EXIF GPS can be edited if tampered with."
                )

            ela_score, ela_spatial_ratio = compute_ela_details(img)
            if ela_score is not None:
                notes.append(
                    f"Compression residual check (ELA): {ela_score}/100 with spatial uniformity ratio {ela_spatial_ratio}x."
                )
                if ela_spatial_ratio is not None and ela_spatial_ratio >= 3.2 and ela_score >= 4.0:
                    inconsistencies.append(
                        f"Localized compression difference detected (ELA spatial ratio {ela_spatial_ratio}x), suggesting a region may have been edited or pasted."
                    )

        return {
            "width": width,
            "height": height,
            "img_format": img_format,
            "exif_present": exif_present,
            "camera_make": camera_make,
            "camera_model": camera_model,
            "software_used": software_used,
            "captured_at": captured_at,
            "timezone_offset": timezone_offset,
            "gps_latitude": gps_lat,
            "gps_longitude": gps_lon,
            "gps_altitude": gps_alt,
            "inconsistencies": inconsistencies,
            "raw_exif": raw_exif,
            "forensic_notes": " ".join(notes),
            "ela_score": ela_score,
            "ela_spatial_ratio": ela_spatial_ratio,
            "dhash": dhash,
            "ahash": ahash,
            "mean_brightness": mean_brightness,
            "saturation_mean": saturation_mean,
            "c2pa_present": c2pa_present,
            "is_screenshot_dimensions": is_screenshot_dims,
        }

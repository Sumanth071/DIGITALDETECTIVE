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
)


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


def compute_ela_score(image: Image.Image, quality: int = 90) -> Optional[float]:
    """Compute a normalized Error Level Analysis (ELA) residual score (0-100)."""
    try:
        rgb = image.convert("RGB")
        buffer = BytesIO()
        rgb.save(buffer, format="JPEG", quality=quality)
        buffer.seek(0)
        recompressed = Image.open(buffer).convert("RGB")
        diff = ImageChops.difference(rgb, recompressed)
        stat = ImageStat.Stat(diff)
        mean_diff = sum(stat.mean) / 3.0
        # Normalize roughly: typical untouched JPEG mean diff ~1-6, heavy edits/PNG ~5-25+
        score = min(100.0, round(mean_diff * 4.0, 2))
        return score
    except Exception:
        return None


class ImageMetadataService:
    """Real local EXIF, PNG chunk, XMP, and ELA forensic metadata extractor."""

    def analyze(self, file_path: str) -> Dict[str, Any]:
        path = Path(file_path)
        inconsistencies: List[str] = []
        raw_exif: Dict[str, Any] = {}
        notes: List[str] = []

        with Image.open(path) as img:
            width, height = img.size
            img_format = img.format or path.suffix.lstrip(".").upper()
            info_dict = dict(img.info or {})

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

                # Read Exif IFD (0x8769) for DateTimeOriginal / DateTimeDigitized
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

            if not exif_present:
                notes.append(
                    "No EXIF metadata found. Social media platforms (X, WhatsApp, Instagram, Facebook), messaging apps, screenshots, and many AI generators routinely strip EXIF headers. Absence of EXIF alone does not prove manipulation."
                )
            else:
                notes.append(
                    f"Extracted {len(raw_exif)} metadata entries from {img_format} file ({width}x{height})."
                )

            if gps_lat is not None and gps_lon is not None:
                notes.append(
                    f"Embedded GPS coordinates detected ({gps_lat}, {gps_lon}). Note: EXIF GPS can be edited or spoofed."
                )

            ela_score = compute_ela_score(img)
            if ela_score is not None:
                notes.append(
                    f"Error Level Analysis (ELA) re-compression residual score: {ela_score}/100 (supporting compression signal only; varies with image format and re-saves)."
                )

        return {
            "width": width,
            "height": height,
            "exif_present": exif_present,
            "camera_make": camera_make,
            "camera_model": camera_model,
            "software_used": software_used,
            "captured_at": captured_at,
            "gps_latitude": gps_lat,
            "gps_longitude": gps_lon,
            "gps_altitude": gps_alt,
            "inconsistencies": inconsistencies,
            "raw_exif": raw_exif,
            "forensic_notes": " ".join(notes),
            "ela_score": ela_score,
        }

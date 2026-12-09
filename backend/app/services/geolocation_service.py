import base64
import json
from pathlib import Path
from typing import Any, Dict, Optional

import httpx
from openai import AsyncOpenAI

from app.core.config import get_settings


class GeoLocationService:
    """
    Independent Image Geolocation Estimation Service.
    Combines verified EXIF GPS (when present), OpenAI Vision clue analysis,
    and OpenCage/Nominatim geocoding. Never claims exact locations without sufficient evidence.
    """

    async def estimate(
        self,
        file_path: str,
        metadata: Dict[str, Any],
        submitted_context: Optional[str] = None,
        demo_mode: bool = False,
    ) -> Dict[str, Any]:
        settings = get_settings()
        gps_lat = metadata.get("gps_latitude")
        gps_lon = metadata.get("gps_longitude")

        # 1. If EXIF GPS is embedded, try real reverse geocoding first
        exif_geo: Optional[Dict[str, Any]] = None
        if gps_lat is not None and gps_lon is not None:
            exif_geo = await self._reverse_geocode(gps_lat, gps_lon, settings)

        # 2. If OpenAI Vision is configured, analyze visual clues
        if settings.OPENAI_API_KEY:
            try:
                vision_geo = await self._analyze_with_vision(
                    file_path, settings.OPENAI_API_KEY, settings.OPENAI_VISION_MODEL, submitted_context
                )
                if exif_geo:
                    vision_geo["visual_clues"].append(
                        f"EXIF GPS coordinates present ({gps_lat}, {gps_lon}) resolving near {exif_geo.get('display_name', 'unknown area')}."
                    )
                    if not vision_geo["coordinates_supported"]:
                        vision_geo["latitude"] = gps_lat
                        vision_geo["longitude"] = gps_lon
                        vision_geo["coordinates_supported"] = True
                        vision_geo["possible_country"] = vision_geo["possible_country"] or exif_geo.get("country")
                        vision_geo["possible_region"] = vision_geo["possible_region"] or exif_geo.get("region")
                        vision_geo["possible_city"] = vision_geo["possible_city"] or exif_geo.get("city")
                return vision_geo
            except Exception as exc:
                if exif_geo:
                    return {
                        "provider": "EXIF GPS + Reverse Geocoder",
                        "status": "completed",
                        "is_demo": False,
                        "possible_country": exif_geo.get("country"),
                        "possible_region": exif_geo.get("region"),
                        "possible_city": exif_geo.get("city"),
                        "latitude": gps_lat,
                        "longitude": gps_lon,
                        "coordinates_supported": True,
                        "confidence_level": "moderate",
                        "confidence_score": 0.65,
                        "visual_clues": [f"Embedded EXIF GPS coordinates ({gps_lat}, {gps_lon})"],
                        "alternative_possibilities": ["EXIF GPS tags can be manually edited or spoofed."],
                        "reasoning": f"Location derived from EXIF GPS metadata ({exif_geo.get('display_name')}). Vision analysis failed: {exc}",
                        "limitations": "Vision clue corroboration failed; relies solely on editable EXIF GPS metadata.",
                    }
                return {
                    "provider": "OpenAI Vision Geolocation",
                    "status": "error",
                    "is_demo": False,
                    "possible_country": None,
                    "possible_region": None,
                    "possible_city": None,
                    "latitude": None,
                    "longitude": None,
                    "coordinates_supported": False,
                    "confidence_level": "insufficient",
                    "confidence_score": None,
                    "visual_clues": [],
                    "alternative_possibilities": [],
                    "reasoning": f"Vision geolocation analysis failed: {exc}",
                    "limitations": "Unable to complete geolocation due to API error.",
                }

        # 3. No OpenAI key, but EXIF GPS is genuinely present!
        if exif_geo or (gps_lat is not None and gps_lon is not None):
            display = exif_geo.get("display_name") if exif_geo else f"{gps_lat}, {gps_lon}"
            return {
                "provider": "EXIF GPS + OpenStreetMap/OpenCage",
                "status": "completed",
                "is_demo": False,
                "possible_country": exif_geo.get("country") if exif_geo else None,
                "possible_region": exif_geo.get("region") if exif_geo else None,
                "possible_city": exif_geo.get("city") if exif_geo else None,
                "latitude": gps_lat,
                "longitude": gps_lon,
                "coordinates_supported": True,
                "confidence_level": "moderate",
                "confidence_score": 0.62,
                "visual_clues": [
                    f"Real EXIF GPS metadata found in image header: {gps_lat}, {gps_lon}",
                    f"Reverse geocoded area: {display}",
                ],
                "alternative_possibilities": [
                    "EXIF GPS coordinates may be altered, stripped, or reflect camera/device sync inaccuracies."
                ],
                "reasoning": "Derived from genuine embedded EXIF GPS metadata. Visual scene verification requires OPENAI_API_KEY.",
                "limitations": "Visual landmark/signage analysis unavailable without OPENAI_API_KEY.",
            }

        # 4. No EXIF GPS and no Vision key
        if not demo_mode:
            return {
                "provider": "Geolocation Estimator (Unconfigured)",
                "status": "unavailable",
                "is_demo": False,
                "possible_country": None,
                "possible_region": None,
                "possible_city": None,
                "latitude": None,
                "longitude": None,
                "coordinates_supported": False,
                "confidence_level": "insufficient",
                "confidence_score": None,
                "visual_clues": [],
                "alternative_possibilities": [],
                "reasoning": "Geolocation could not be estimated: image contains no EXIF GPS tags and OPENAI_API_KEY is not configured for visual clue extraction.",
                "limitations": "Configure OPENAI_API_KEY to enable AI visual geolocation analysis.",
            }

        # 5. Demo mode simulation
        return {
            "provider": "Visual Geolocation [DEMO DATA]",
            "status": "completed",
            "is_demo": True,
            "possible_country": "Insufficient Visual Evidence (Demo Assessment)",
            "possible_region": None,
            "possible_city": None,
            "latitude": None,
            "longitude": None,
            "coordinates_supported": False,
            "confidence_level": "low",
            "confidence_score": None,
            "visual_clues": [
                "[DEMO DATA] Checked for road signs, architectural style, script/language, vegetation, terrain, and street furniture.",
                "[DEMO DATA] No live Vision API key configured; refusing to fabricate exact city or map coordinates.",
            ],
            "alternative_possibilities": [
                "[DEMO DATA] Multiple temperate or urban regions share generic visual traits when signage and landmarks are absent."
            ],
            "reasoning": (
                "DEMO DATA: Simulated geolocation output because OPENAI_API_KEY is not configured and no EXIF GPS was embedded. "
                "Per verification policy, exact coordinates are never guessed without unambiguous visual landmarks."
            ),
            "limitations": "Simulated DEMO DATA only. Provide OPENAI_API_KEY for real multimodal visual clue extraction.",
        }

    async def _reverse_geocode(self, lat: float, lon: float, settings: Any) -> Optional[Dict[str, Any]]:
        try:
            if settings.OPENCAGE_API_KEY:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    r = await client.get(
                        "https://api.opencagedata.com/geocode/v1/json",
                        params={"q": f"{lat}+{lon}", "key": settings.OPENCAGE_API_KEY},
                    )
                    r.raise_for_status()
                    data = r.json()
                    results = data.get("results", [])
                    if results:
                        comp = results[0].get("components", {})
                        return {
                            "country": comp.get("country"),
                            "region": comp.get("state") or comp.get("region"),
                            "city": comp.get("city") or comp.get("town") or comp.get("village"),
                            "display_name": results[0].get("formatted"),
                        }
            if settings.ENABLE_NOMINATIM_GEOCODING:
                async with httpx.AsyncClient(
                    timeout=10.0,
                    headers={"User-Agent": "DigitalDetectiveOSINT/1.0"},
                ) as client:
                    r = await client.get(
                        "https://nominatim.openstreetmap.org/reverse",
                        params={"lat": lat, "lon": lon, "format": "jsonv2"},
                    )
                    r.raise_for_status()
                    data = r.json()
                    addr = data.get("address", {})
                    return {
                        "country": addr.get("country"),
                        "region": addr.get("state") or addr.get("county"),
                        "city": addr.get("city") or addr.get("town") or addr.get("village"),
                        "display_name": data.get("display_name"),
                    }
        except Exception:
            return None
        return None

    async def _analyze_with_vision(
        self,
        file_path: str,
        api_key: str,
        model: str,
        submitted_context: Optional[str],
    ) -> Dict[str, Any]:
        raw_bytes = Path(file_path).read_bytes()
        ext = Path(file_path).suffix.lower().lstrip(".") or "jpeg"
        if ext == "jpg":
            ext = "jpeg"
        b64 = base64.b64encode(raw_bytes).decode("utf-8")

        prompt = (
            "You are an OSINT geolocation analyst. Inspect ONLY observable visual clues in this image: "
            "road signs, buildings/architecture, language/scripts, vegetation, terrain, street infrastructure, "
            "license plates, power poles, and recognizable landmarks.\n"
            f"User-supplied context (treat as unverified claim): {submitted_context or 'None'}\n\n"
            "Rules:\n"
            "- NEVER guess or fabricate exact coordinates or a specific city unless a uniquely identifiable landmark or unambiguous signage supports it.\n"
            "- If clues are insufficient (e.g., indoor shot, close-up, generic sky, synthetic scene), set confidence_level to 'insufficient' or 'low' and coordinates_supported to false.\n"
            "Respond strictly in JSON with keys:\n"
            "possible_country (string|null), possible_region (string|null), possible_city (string|null), "
            "latitude (number|null), longitude (number|null), coordinates_supported (boolean), "
            "confidence_level ('high'|'moderate'|'low'|'insufficient'), confidence_score (number 0-1 or null), "
            "visual_clues (array of strings), alternative_possibilities (array of strings), "
            "reasoning (string), limitations (string)."
        )

        client = AsyncOpenAI(api_key=api_key)
        resp = await client.chat.completions.create(
            model=model,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/{ext};base64,{b64}"}},
                    ],
                }
            ],
            temperature=0.2,
            max_tokens=700,
        )
        parsed = json.loads(resp.choices[0].message.content or "{}")
        return {
            "provider": f"OpenAI Vision ({model})",
            "status": "completed",
            "is_demo": False,
            "possible_country": parsed.get("possible_country"),
            "possible_region": parsed.get("possible_region"),
            "possible_city": parsed.get("possible_city"),
            "latitude": parsed.get("latitude") if parsed.get("coordinates_supported") else None,
            "longitude": parsed.get("longitude") if parsed.get("coordinates_supported") else None,
            "coordinates_supported": bool(parsed.get("coordinates_supported", False)),
            "confidence_level": parsed.get("confidence_level", "insufficient"),
            "confidence_score": parsed.get("confidence_score"),
            "visual_clues": parsed.get("visual_clues", []),
            "alternative_possibilities": parsed.get("alternative_possibilities", []),
            "reasoning": parsed.get("reasoning", ""),
            "limitations": parsed.get(
                "limitations",
                "Visual geolocation relies on visible environmental cues and cannot verify exact location without corroboration.",
            ),
        }

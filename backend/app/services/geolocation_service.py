import base64
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from openai import AsyncOpenAI

from app.core.config import get_settings


def _timezone_region_hint(offset: Optional[str]) -> Optional[str]:
    if not offset:
        return None
    mapping = {
        "+00:00": "UTC+00:00 (Western Europe / West Africa)",
        "+01:00": "UTC+01:00 (Central Europe / West-Central Africa)",
        "+02:00": "UTC+02:00 (Eastern Europe / Southern Africa / Middle East)",
        "+03:00": "UTC+03:00 (Eastern Europe / East Africa / Arabian Peninsula)",
        "+05:30": "UTC+05:30 (India / Sri Lanka)",
        "+08:00": "UTC+08:00 (East Asia / Southeast Asia / Western Australia)",
        "+09:00": "UTC+09:00 (Japan / Korea)",
        "-05:00": "UTC-05:00 (Eastern North America / Western South America)",
        "-06:00": "UTC-06:00 (Central North America)",
        "-07:00": "UTC-07:00 (Mountain North America)",
        "-08:00": "UTC-08:00 (Pacific North America)",
    }
    return mapping.get(offset.strip(), f"Camera clock offset {offset.strip()}")


class GeoLocationService:
    """
    Image & Media Geolocation Estimation Service.
    Combines real EXIF/QuickTime GPS coordinates, OpenCage/Nominatim reverse geocoding,
    camera timezone offset hints, and OpenAI Vision landmark/signage analysis.
    Never guesses or fabricates coordinates without sufficient evidence.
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
        tz_hint = _timezone_region_hint(metadata.get("timezone_offset"))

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
                        f"Camera GPS coordinates ({gps_lat}, {gps_lon}) point to {exif_geo.get('display_name', 'this area')}."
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
                if exif_geo or (gps_lat is not None and gps_lon is not None):
                    return self._build_gps_result(gps_lat, gps_lon, exif_geo, tz_hint, f"Visual AI check unavailable ({exc})")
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
                    "reasoning": f"Location could not be checked with AI Vision due to an API error: {exc}",
                    "limitations": "Unable to complete visual geolocation due to API error.",
                }

        # 3. Genuine EXIF GPS is present!
        if gps_lat is not None and gps_lon is not None:
            return self._build_gps_result(gps_lat, gps_lon, exif_geo, tz_hint)

        # 4. No EXIF GPS and no OpenAI Vision key: inspect real local clues honestly
        clues: List[str] = []
        if tz_hint:
            clues.append(f"Camera time-zone setting suggests {tz_hint}, though device clocks can be set manually.")
        if metadata.get("camera_make") or metadata.get("camera_model"):
            cam = f"{metadata.get('camera_make') or ''} {metadata.get('camera_model') or ''}".strip()
            clues.append(f"Captured on {cam}, but GPS location tagging was turned off or stripped.")
        else:
            clues.append("No GPS coordinates or location tags are stored inside the file.")

        if not demo_mode:
            return {
                "provider": "Geolocation Estimator (Local Metadata)",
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
                "visual_clues": clues,
                "alternative_possibilities": [
                    "Without GPS tags or visual landmark AI analysis (OPENAI_API_KEY), the exact location cannot be determined."
                ],
                "reasoning": (
                    "We could not identify where this image was taken because the file contains no GPS coordinates "
                    "and AI visual landmark recognition is not configured."
                ),
                "limitations": "Configure OPENAI_API_KEY to enable visual landmark, street-sign, and language geolocation.",
            }

        return {
            "provider": "Geolocation Estimator (Local Metadata & Clues)",
            "status": "completed",
            "is_demo": False,
            "possible_country": None,
            "possible_region": tz_hint,
            "possible_city": None,
            "latitude": None,
            "longitude": None,
            "coordinates_supported": False,
            "confidence_level": "insufficient",
            "confidence_score": None,
            "visual_clues": clues
            + [
                "Visual scene inspection for street signs, architectural style, and scripts requires an OpenAI Vision key.",
            ],
            "alternative_possibilities": [
                "Because no GPS tags were found in the file, GeoTraceAI refuses to guess a city or pin on the map."
            ],
            "reasoning": (
                "The location of this image cannot be reliably identified from the file alone: there are no embedded GPS tags, "
                "and AI visual landmark scanning is not currently active. GeoTraceAI never guesses a location without real evidence."
            ),
            "limitations": "Add OPENAI_API_KEY in backend .env to enable AI-based visual landmark and signage geolocation.",
        }

    def _build_gps_result(
        self,
        gps_lat: float,
        gps_lon: float,
        exif_geo: Optional[Dict[str, Any]],
        tz_hint: Optional[str],
        extra_note: Optional[str] = None,
    ) -> Dict[str, Any]:
        country = exif_geo.get("country") if exif_geo else None
        region = exif_geo.get("region") if exif_geo else None
        city = exif_geo.get("city") if exif_geo else None
        display = exif_geo.get("display_name") if exif_geo else f"Coordinates ({gps_lat}, {gps_lon})"
        clues = [
            f"Real GPS coordinates found inside the file header: {gps_lat}, {gps_lon}.",
        ]
        if exif_geo and exif_geo.get("display_name"):
            clues.append(f"OpenStreetMap address lookup matched: {display}.")
        if tz_hint:
            clues.append(f"Camera timezone tag: {tz_hint}.")

        place_parts = [p for p in [city, region, country] if p]
        place_str = ", ".join(place_parts) if place_parts else f"({gps_lat}, {gps_lon})"

        return {
            "provider": "EXIF GPS + OpenStreetMap Geocoder",
            "status": "completed",
            "is_demo": False,
            "possible_country": country or "GPS Coordinates Embedded",
            "possible_region": region,
            "possible_city": city,
            "latitude": gps_lat,
            "longitude": gps_lon,
            "coordinates_supported": True,
            "confidence_level": "moderate",
            "confidence_score": 0.72 if exif_geo else 0.6,
            "visual_clues": clues,
            "alternative_possibilities": [
                "Note: Embedded GPS tags can occasionally be edited or reflect an out-of-sync device clock, so verify landmarks if high certainty is required."
            ],
            "reasoning": (
                f"Embedded GPS data inside the file places this capture near {place_str}. "
                + (extra_note or "OpenStreetMap lookup resolved these coordinates to a real geographic area.")
            ),
            "limitations": "Derived from embedded device GPS tags; visual landmark cross-checking adds extra confirmation when OpenAI Vision is enabled.",
        }

    async def _reverse_geocode(self, lat: float, lon: float, settings: Any) -> Optional[Dict[str, Any]]:
        try:
            if settings.OPENCAGE_API_KEY:
                async with httpx.AsyncClient(timeout=4.0) as client:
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
                    timeout=4.0,
                    headers={"User-Agent": "GeoTraceAI-OSINT/2.0", "Accept-Language": "en"},
                ) as client:
                    r = await client.get(
                        "https://nominatim.openstreetmap.org/reverse",
                        params={"lat": lat, "lon": lon, "format": "jsonv2", "accept-language": "en"},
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
            "- Write reasoning in clear, plain English understandable by non-technical users.\n"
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

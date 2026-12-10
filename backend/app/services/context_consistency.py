import base64
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from bs4 import BeautifulSoup
import httpx
from openai import AsyncOpenAI

from app.core.config import get_settings
from app.services.claim_extraction import _is_safe_public_url


YEAR_PATTERN = re.compile(r"\b(199\d|20[0-2]\d)\b")
URGENCY_KEYWORDS = ("breaking", "just happened", "live now", "today", "yesterday", "this morning", "tonight")
REALISM_CLAIM_KEYWORDS = ("unedited", "real photo", "raw photo", "genuine photo", "authentic photo", "captured live")
NIGHT_KEYWORDS = ("midnight", "nighttime", "at night", "darkness", "after dark")
DAY_KEYWORDS = ("broad daylight", "midday", "sunny afternoon", "noon", "bright sunlight")

COUNTRY_ALIASES = {
    "usa": "united states",
    "u.s.": "united states",
    "us": "united states",
    "united states": "united states",
    "uk": "united kingdom",
    "britain": "united kingdom",
    "england": "united kingdom",
    "czechia": "czechia",
    "czech republic": "czechia",
    "česko": "czechia",
    "prague": "czechia",
    "praha": "czechia",
    "india": "india",
    "delhi": "india",
    "mumbai": "india",
    "hyderabad": "india",
    "bangalore": "india",
    "japan": "japan",
    "tokyo": "japan",
    "france": "france",
    "paris": "france",
    "germany": "germany",
    "berlin": "germany",
    "ukraine": "ukraine",
    "kyiv": "ukraine",
    "russia": "russia",
    "moscow": "russia",
    "china": "china",
    "beijing": "china",
    "canada": "canada",
    "australia": "australia",
    "italy": "italy",
    "rome": "italy",
    "spain": "spain",
    "madrid": "spain",
    "brazil": "brazil",
    "israel": "israel",
    "gaza": "palestine",
}


def _extract_year(text: Optional[str]) -> Optional[int]:
    if not text:
        return None
    matches = YEAR_PATTERN.findall(text)
    if not matches:
        return None
    return int(matches[0])


def _extract_claimed_countries(text: Optional[str]) -> List[str]:
    if not text:
        return []
    lower = text.lower()
    found: List[str] = []
    for token, canonical in COUNTRY_ALIASES.items():
        if re.search(rf"\b{re.escape(token)}\b", lower):
            if canonical not in found:
                found.append(canonical)
    return found


class ContextConsistencyService:
    """
    Cross-checks media evidence (metadata, geolocation, reverse search, AI signals, source webpage)
    against the user-supplied caption/claim to detect out-of-context usage and media-text inconsistencies.
    """

    async def inspect_source_url(self, source_url: Optional[str]) -> Dict[str, Any]:
        if not source_url:
            return {"verified": False}
        safe, err = _is_safe_public_url(source_url)
        if not safe:
            return {"verified": False, "error": err}
        try:
            async with httpx.AsyncClient(
                timeout=8.0,
                follow_redirects=True,
                headers={"User-Agent": "GeoTraceAI-OSINT/2.0 (+media-verification)"},
            ) as client:
                resp = await client.get(source_url)
                resp.raise_for_status()
                html = resp.text[:250000]
            soup = BeautifulSoup(html, "html.parser")
            title = soup.title.string.strip() if soup.title and soup.title.string else None
            og_title = None
            og_desc = None
            pub_date = None
            for meta in soup.find_all("meta"):
                prop = (meta.get("property") or meta.get("name") or "").lower()
                content = (meta.get("content") or "").strip()
                if not content:
                    continue
                if prop in ("og:title", "twitter:title") and not og_title:
                    og_title = content
                elif prop in ("og:description", "description", "twitter:description") and not og_desc:
                    og_desc = content
                elif prop in ("article:published_time", "og:updated_time", "date", "pubdate") and not pub_date:
                    pub_date = content
            if not pub_date:
                t_el = soup.find("time")
                if t_el:
                    pub_date = t_el.get("datetime") or t_el.get_text(strip=True)
            return {
                "verified": True,
                "url": source_url,
                "domain": urlparse(source_url).netloc,
                "title": og_title or title,
                "description": og_desc,
                "publication_date": pub_date,
            }
        except Exception as exc:
            return {"verified": False, "error": str(exc)}

    async def evaluate(
        self,
        media_kind: str,
        file_path: Optional[str],
        metadata: Dict[str, Any],
        geo_result: Optional[Dict[str, Any]],
        reverse_results: List[Dict[str, Any]],
        ai_result: Optional[Dict[str, Any]],
        submitted_context: Optional[str],
        source_url: Optional[str] = None,
        source_page_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        context_text = (submitted_context or "").strip()
        mismatch_reasons: List[str] = []
        supporting_checks: List[str] = []

        temporal_match = "unknown"
        geographic_match = "unknown"
        scene_match = "unknown"

        # 1. Temporal Consistency Check
        claimed_year = _extract_year(context_text)
        has_urgency = any(k in context_text.lower() for k in URGENCY_KEYWORDS)
        current_year = datetime.now(timezone.utc).year

        captured_at = metadata.get("captured_at") or metadata.get("creation_time")
        captured_year = _extract_year(captured_at)

        reverse_years: List[int] = []
        for r in reverse_results:
            if r.get("publication_date"):
                ry = _extract_year(str(r.get("publication_date")))
                if ry:
                    reverse_years.append(ry)
            if r.get("context_mismatch"):
                mismatch_reasons.append(
                    r.get("context_notes")
                    or "Reverse search found an earlier online appearance that does not match your caption."
                )
                temporal_match = "mismatch"

        if source_page_info and source_page_info.get("verified") and source_page_info.get("publication_date"):
            sy = _extract_year(source_page_info["publication_date"])
            if sy:
                reverse_years.append(sy)

        earliest_known_year = min(reverse_years) if reverse_years else None
        reference_year = captured_year or earliest_known_year

        if reference_year and claimed_year:
            if abs(reference_year - claimed_year) >= 1:
                temporal_match = "mismatch"
                src_label = "embedded file timestamp" if captured_year else "earlier online publication"
                mismatch_reasons.append(
                    f"Date mismatch: the {src_label} is from {reference_year}, but the accompanying text mentions {claimed_year}."
                )
            else:
                temporal_match = "consistent"
                supporting_checks.append(
                    f"Dates align: both the media record ({reference_year}) and the caption ({claimed_year}) refer to the same year."
                )
        elif reference_year and has_urgency and reference_year < current_year:
            temporal_match = "mismatch"
            mismatch_reasons.append(
                f"Out-of-context timing: the text claims this is a breaking or recent event, but the media record dates back to {reference_year}."
            )

        # 2. Geographic Consistency Check
        claimed_countries = _extract_claimed_countries(context_text)
        detected_country = (geo_result or {}).get("possible_country")
        detected_blob = " ".join(
            str(x)
            for x in [
                detected_country,
                (geo_result or {}).get("possible_region"),
                (geo_result or {}).get("possible_city"),
            ]
            if x
        ).lower()
        if claimed_countries and detected_country and "insufficient" not in detected_country.lower():
            matched_geo = any(c in detected_blob or detected_country.lower() in c for c in claimed_countries)
            if matched_geo:
                geographic_match = "consistent"
                supporting_checks.append(
                    f"Location matches: the caption agrees with the detected location ({detected_country})."
                )
            else:
                geographic_match = "mismatch"
                mismatch_reasons.append(
                    f"Location mismatch: the caption refers to {', '.join(c.title() for c in claimed_countries)}, "
                    f"whereas location metadata/clues point to {detected_country}."
                )

        # 3. Authenticity vs. Claimed Realism Consistency
        ai_label = (ai_result or {}).get("detection_label")
        claims_real = any(k in context_text.lower() for k in REALISM_CLAIM_KEYWORDS)
        if claims_real and ai_label == "likely_ai":
            scene_match = "mismatch"
            mismatch_reasons.append(
                "Authenticity conflict: the caption describes this as an unedited real-world capture, "
                "but forensic inspection indicates it was generated by AI."
            )
        elif claims_real and metadata.get("is_screenshot_dimensions"):
            scene_match = "mismatch"
            mismatch_reasons.append(
                "Format conflict: the caption claims an unedited original photo, yet the file size matches a screenshot with no camera tags."
            )

        # 4. Scene / Lighting Consistency (images)
        brightness = metadata.get("mean_brightness")
        if media_kind == "image" and isinstance(brightness, (int, float)) and context_text:
            ctx_lower = context_text.lower()
            if any(k in ctx_lower for k in NIGHT_KEYWORDS) and brightness > 165:
                scene_match = "mismatch"
                mismatch_reasons.append(
                    "Lighting mismatch: the caption describes a night scene, but the image pixels show bright daytime lighting."
                )
            elif any(k in ctx_lower for k in DAY_KEYWORDS) and brightness < 42:
                scene_match = "mismatch"
                mismatch_reasons.append(
                    "Lighting mismatch: the caption describes bright daylight, but the image is predominantly dark."
                )

        # 5. Source URL Title / Description Alignment
        source_verified = bool(source_page_info and source_page_info.get("verified"))
        if source_verified and context_text:
            page_blob = f"{source_page_info.get('title') or ''} {source_page_info.get('description') or ''}".lower()
            ctx_words = {w for w in re.findall(r"[a-z]{4,}", context_text.lower())}
            page_words = {w for w in re.findall(r"[a-z]{4,}", page_blob)}
            overlap = ctx_words & page_words
            if page_words and ctx_words:
                if len(overlap) == 0:
                    mismatch_reasons.append(
                        f"Source page mismatch: the linked page ('{source_page_info.get('title') or source_page_info.get('domain')}') "
                        "does not appear to match the topic described in your caption."
                    )
                    if scene_match == "unknown":
                        scene_match = "mismatch"
                else:
                    supporting_checks.append(
                        f"Source page check: the linked webpage ('{source_page_info.get('title') or source_page_info.get('domain')}') shares key terms with the submitted context."
                    )

        # 6. Optional OpenAI Vision Semantic Image-Text Check
        settings = get_settings()
        if (
            media_kind == "image"
            and file_path
            and context_text
            and settings.OPENAI_API_KEY
        ):
            try:
                vision_check = await self._openai_image_text_check(
                    file_path, context_text, settings.OPENAI_API_KEY, settings.OPENAI_VISION_MODEL
                )
                if vision_check.get("matches_caption") is False:
                    scene_match = "mismatch"
                    mismatch_reasons.append(
                        vision_check.get("explanation")
                        or "AI visual review found that the scene in the image does not match the accompanying caption."
                    )
                elif vision_check.get("matches_caption") is True:
                    if scene_match == "unknown":
                        scene_match = "consistent"
                    supporting_checks.append(
                        vision_check.get("explanation")
                        or "AI visual inspection confirmed the visible scene aligns with the submitted caption."
                    )
            except Exception:
                pass

        # Compute clean overall consistency outcome
        if not context_text and not source_url and not reverse_results:
            overall_status = "not_applicable"
            consistency_score = None
            explanation = (
                "No caption, claim, or source link was provided to compare against the media, "
                "so out-of-context caption checking was not needed."
            )
        elif mismatch_reasons:
            overall_status = "mismatch_detected"
            consistency_score = max(12.0, round(85.0 - 28.0 * len(mismatch_reasons), 1))
            explanation = (
                "Warning — we spotted a mismatch between the media and the story or caption attached to it. "
                "This often happens when a real photo or video from another time or place is shared out of context."
            )
        elif supporting_checks:
            overall_status = "consistent"
            consistency_score = min(92.0, round(68.0 + 10.0 * len(supporting_checks), 1))
            explanation = (
                "The details we checked (such as dates, locations, or linked source pages) match the story or caption provided."
            )
        else:
            overall_status = "inconclusive"
            consistency_score = 50.0
            explanation = (
                "A caption was provided, but there were not enough date, location, or online source clues in the file "
                "to confirm or rule out whether the media is being used out of context."
            )

        return {
            "overall_status": overall_status,
            "consistency_score": consistency_score,
            "temporal_match": temporal_match,
            "geographic_match": geographic_match,
            "scene_match": scene_match,
            "source_url_verified": source_verified,
            "mismatch_reasons": mismatch_reasons,
            "supporting_checks": supporting_checks,
            "plain_english_explanation": explanation,
        }

    async def _openai_image_text_check(
        self, file_path: str, context_text: str, api_key: str, model: str
    ) -> Dict[str, Any]:
        raw_bytes = Path(file_path).read_bytes()
        ext = Path(file_path).suffix.lower().lstrip(".") or "jpeg"
        if ext == "jpg":
            ext = "jpeg"
        b64 = base64.b64encode(raw_bytes).decode("utf-8")

        prompt = (
            "Compare the visual scene in this image with the user's caption/claim below. "
            "Could this image plausibly depict what the caption claims, or is there an obvious visual contradiction?\n"
            f"Caption/Claim: {context_text[:1000]}\n\n"
            "Return JSON with keys: matches_caption (boolean or null if impossible to tell), "
            "explanation (one clear plain-English sentence)."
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
            temperature=0.1,
            max_tokens=220,
        )
        return json.loads(resp.choices[0].message.content or "{}")

import base64
import json
from pathlib import Path
from typing import Any, Dict, List

import httpx
from openai import AsyncOpenAI

from app.core.config import get_settings


class ImageAuthenticityService:
    """
    Independent Image AI-Generated Content & Manipulation Detection Service.
    Integrates Sightengine GenAI, Hive Moderation, OpenAI Vision forensic visual inspection,
    and local metadata/ELA forensic signals.
    """

    async def analyze(
        self,
        file_path: str,
        metadata: Dict[str, Any],
        demo_mode: bool = False,
    ) -> Dict[str, Any]:
        settings = get_settings()
        local_signals: List[str] = []

        for inc in metadata.get("inconsistencies", []):
            local_signals.append(inc)
        if metadata.get("ela_score") is not None:
            local_signals.append(
                f"ELA compression residual score: {metadata['ela_score']}/100 (supporting compression clue only)."
            )

        # Check explicit AI generator signature in local metadata (real forensic evidence)
        has_ai_meta = any("AI generation software signature" in s for s in local_signals)

        # 1. Sightengine GenAI detector
        if settings.SIGHTENGINE_API_USER and settings.SIGHTENGINE_API_SECRET:
            try:
                return await self._detect_sightengine(
                    file_path,
                    settings.SIGHTENGINE_API_USER,
                    settings.SIGHTENGINE_API_SECRET,
                    local_signals,
                )
            except Exception as exc:
                local_signals.append(f"Sightengine API error: {exc}")

        # 2. Hive Moderation AI image detector
        if settings.HIVE_API_KEY:
            try:
                return await self._detect_hive(file_path, settings.HIVE_API_KEY, local_signals)
            except Exception as exc:
                local_signals.append(f"Hive AI detection error: {exc}")

        # 3. OpenAI Vision forensic pattern analysis
        if settings.OPENAI_API_KEY:
            try:
                return await self._detect_openai_vision(
                    file_path,
                    settings.OPENAI_API_KEY,
                    settings.OPENAI_VISION_MODEL,
                    local_signals,
                    has_ai_meta,
                )
            except Exception as exc:
                local_signals.append(f"OpenAI Vision forensic check error: {exc}")

        # 4. Real local metadata explicitly indicates AI software even without external API
        if has_ai_meta:
            return {
                "target_type": "image",
                "provider": "Local Metadata Forensics",
                "model_name": "EXIF/PNG Chunk Inspector",
                "status": "completed",
                "is_demo": False,
                "detection_label": "likely_ai",
                "probability_score": None,
                "confidence_level": "moderate",
                "signals": local_signals,
                "explanation": (
                    "Embedded file metadata directly references an AI image generation tool. "
                    "External pixel-level AI detection APIs were not configured, so no pixel probability score is reported."
                ),
                "limitations": (
                    "Metadata tags can be modified; external pixel-level detector (Sightengine/Hive) was not configured."
                ),
            }

        # 5. Unconfigured without demo fallback
        if not demo_mode:
            return {
                "target_type": "image",
                "provider": "Image AI Detector (Unconfigured)",
                "model_name": "None",
                "status": "unavailable",
                "is_demo": False,
                "detection_label": "unavailable",
                "probability_score": None,
                "confidence_level": "insufficient",
                "signals": local_signals,
                "explanation": (
                    "AI-generated image detection could not be completed because SIGHTENGINE_API_USER/SECRET, "
                    "HIVE_API_KEY, and OPENAI_API_KEY are not configured."
                ),
                "limitations": "Only local EXIF and ELA metadata inspection was performed.",
            }

        # 6. Demo mode simulated adapter
        return {
            "target_type": "image",
            "provider": "Image AI Detection [DEMO DATA]",
            "model_name": "DemoForensicAdapter-v1 (Simulated)",
            "status": "completed",
            "is_demo": True,
            "detection_label": "inconclusive",
            "probability_score": 0.28,
            "confidence_level": "low",
            "signals": local_signals
            + [
                "[DEMO DATA] Simulated inspection of lighting, shadow coherence, texture patterns, and anatomical consistency.",
                "[DEMO DATA] No live Sightengine, Hive, or OpenAI Vision key configured.",
            ],
            "explanation": (
                "DEMO DATA: Simulated forensic result produced because external image AI detection credentials are absent. "
                "Do not treat this score as real forensic evidence."
            ),
            "limitations": (
                "Simulated DEMO DATA. Configure Sightengine, Hive, or OpenAI Vision for genuine model-backed detection."
            ),
        }

    async def _detect_sightengine(
        self, file_path: str, api_user: str, api_secret: str, local_signals: List[str]
    ) -> Dict[str, Any]:
        with open(file_path, "rb") as f:
            files = {"media": ("image.jpg", f, "application/octet-stream")}
            data = {
                "models": "genai",
                "api_user": api_user,
                "api_secret": api_secret,
            }
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post("https://api.sightengine.com/1.0/check.json", data=data, files=files)
                resp.raise_for_status()
                payload = resp.json()

        ai_prob = float(payload.get("type", {}).get("ai_generated", 0.0))
        if ai_prob >= 0.75:
            label, conf = "likely_ai", "high"
        elif ai_prob >= 0.45:
            label, conf = "inconclusive", "moderate"
        else:
            label, conf = "likely_human", "moderate"

        return {
            "target_type": "image",
            "provider": "Sightengine",
            "model_name": "Sightengine GenAI",
            "status": "completed",
            "is_demo": False,
            "detection_label": label,
            "probability_score": round(ai_prob, 4),
            "confidence_level": conf,
            "signals": local_signals + [f"Sightengine GenAI probability score: {round(ai_prob * 100, 1)}%"],
            "explanation": (
                f"Sightengine GenAI classifier returned an AI-generation probability of {round(ai_prob * 100, 1)}%."
            ),
            "limitations": (
                "Automated AI-image classifiers can produce false positives on heavily retouched photos and false negatives on post-processed synthetic images."
            ),
        }

    async def _detect_hive(
        self, file_path: str, api_key: str, local_signals: List[str]
    ) -> Dict[str, Any]:
        headers = {"Authorization": f"Token {api_key}"}
        with open(file_path, "rb") as f:
            files = {"media": ("image.jpg", f, "application/octet-stream")}
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(
                    "https://api.thehive.ai/api/v2/task/sync",
                    headers=headers,
                    files=files,
                )
                resp.raise_for_status()
                payload = resp.json()

        classes = (
            payload.get("status", [{}])[0]
            .get("response", {})
            .get("output", [{}])[0]
            .get("classes", [])
        )
        ai_prob = 0.0
        for c in classes:
            if c.get("class") == "ai_generated":
                ai_prob = float(c.get("score", 0.0))
                break

        label = "likely_ai" if ai_prob >= 0.7 else ("inconclusive" if ai_prob >= 0.4 else "likely_human")
        conf = "high" if ai_prob >= 0.75 or ai_prob <= 0.15 else "moderate"
        return {
            "target_type": "image",
            "provider": "Hive Moderation",
            "model_name": "Hive AI-Generated Detector v2",
            "status": "completed",
            "is_demo": False,
            "detection_label": label,
            "probability_score": round(ai_prob, 4),
            "confidence_level": conf,
            "signals": local_signals + [f"Hive AI-generated score: {round(ai_prob * 100, 1)}%"],
            "explanation": f"Hive AI image detector scored AI generation likelihood at {round(ai_prob * 100, 1)}%.",
            "limitations": "Model outputs are probabilistic and should be corroborated with provenance and reverse search.",
        }

    async def _detect_openai_vision(
        self,
        file_path: str,
        api_key: str,
        model: str,
        local_signals: List[str],
        has_ai_meta: bool,
    ) -> Dict[str, Any]:
        raw_bytes = Path(file_path).read_bytes()
        ext = Path(file_path).suffix.lower().lstrip(".") or "jpeg"
        if ext == "jpg":
            ext = "jpeg"
        b64 = base64.b64encode(raw_bytes).decode("utf-8")

        prompt = (
            "You are a digital media forensics analyst. Inspect this image for visual signs of AI generation or digital manipulation: "
            "1) lighting and shadow consistency, 2) texture artifacts (skin, hair, foliage, fabric), "
            "3) anatomical anomalies (hands, teeth, eyes, ears), 4) distorted text/signage, 5) perspective/geometry errors.\n"
            f"Local metadata signals: {local_signals}\n\n"
            "Rules:\n"
            "- Be cautious and transparent. Vision models are NOT dedicated pixel-level forensic detectors.\n"
            "- Only report observable visual details.\n"
            "Return JSON with keys: detection_label ('likely_human'|'likely_ai'|'potentially_manipulated'|'inconclusive'), "
            "probability_score (number 0-1 representing qualitative AI/manipulation likelihood estimate), "
            "confidence_level ('high'|'moderate'|'low'), signals (array of strings), explanation (string), limitations (string)."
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
            max_tokens=600,
        )
        parsed = json.loads(resp.choices[0].message.content or "{}")
        label = parsed.get("detection_label", "inconclusive")
        if has_ai_meta and label == "likely_human":
            label = "likely_ai"

        return {
            "target_type": "image",
            "provider": "OpenAI Vision Forensic Review",
            "model_name": model,
            "status": "completed",
            "is_demo": False,
            "detection_label": label,
            "probability_score": parsed.get("probability_score"),
            "confidence_level": parsed.get("confidence_level", "low"),
            "signals": local_signals + parsed.get("signals", []),
            "explanation": parsed.get("explanation", ""),
            "limitations": parsed.get(
                "limitations",
                "General-purpose Vision LLMs assess semantic/visual artifacts rather than low-level frequency/PRNU sensor forensics.",
            ),
        }

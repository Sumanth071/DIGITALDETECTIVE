import json
from typing import Any, Dict, List

import httpx
from openai import AsyncOpenAI

from app.core.config import get_settings


class TextAuthenticityService:
    """
    Independent Text AI-Generation Detection Service.
    Integrates GPTZero, Sapling, or OpenAI linguistic assessment.
    Never treats an AI-text detector as definitive proof of authorship.
    """

    async def analyze(self, text: str, demo_mode: bool = False) -> Dict[str, Any]:
        settings = get_settings()
        word_count = len(text.split())

        if word_count < 15:
            return {
                "target_type": "text",
                "provider": "Length Guard",
                "model_name": "Input Validation",
                "status": "completed",
                "is_demo": False,
                "detection_label": "inconclusive",
                "probability_score": None,
                "confidence_level": "insufficient",
                "signals": [f"Text contains only {word_count} words; statistical AI detection is unreliable under 50 words."],
                "explanation": "Submitted text is too short for reliable AI-authorship statistical estimation.",
                "limitations": "AI text detectors require longer samples (typically 50-250+ words) and are never definitive proof of authorship.",
            }

        if settings.GPTZERO_API_KEY:
            try:
                return await self._detect_gptzero(text, settings.GPTZERO_API_KEY)
            except Exception as exc:
                pass

        if settings.SAPLING_API_KEY:
            try:
                return await self._detect_sapling(text, settings.SAPLING_API_KEY)
            except Exception as exc:
                pass

        if settings.OPENAI_API_KEY:
            try:
                return await self._detect_openai(text, settings.OPENAI_API_KEY, settings.OPENAI_TEXT_MODEL)
            except Exception as exc:
                return {
                    "target_type": "text",
                    "provider": "OpenAI Linguistic Assessment",
                    "model_name": settings.OPENAI_TEXT_MODEL,
                    "status": "error",
                    "is_demo": False,
                    "detection_label": "unavailable",
                    "probability_score": None,
                    "confidence_level": "insufficient",
                    "signals": [f"OpenAI request failed: {exc}"],
                    "explanation": "AI text analysis failed due to an upstream API error.",
                    "limitations": "AI-text detection could not be completed.",
                }

        if not demo_mode:
            return {
                "target_type": "text",
                "provider": "Text AI Detector (Unconfigured)",
                "model_name": "None",
                "status": "unavailable",
                "is_demo": False,
                "detection_label": "unavailable",
                "probability_score": None,
                "confidence_level": "insufficient",
                "signals": [],
                "explanation": (
                    "AI-generated text detection could not be completed because GPTZERO_API_KEY, "
                    "SAPLING_API_KEY, and OPENAI_API_KEY are not configured."
                ),
                "limitations": "AI text detectors are probabilistic indicators and never definitive proof of authorship.",
            }

        # Demo mode simulation
        signals = [
            f"[DEMO DATA] Analyzed {word_count} words in demo simulation mode.",
            "[DEMO DATA] Evaluated sentence-length uniformity and formulaic phrasing markers.",
            "Reminder: Even commercial AI text detectors have non-trivial false-positive rates on formal or ESL writing.",
        ]
        return {
            "target_type": "text",
            "provider": "Text AI Detection [DEMO DATA]",
            "model_name": "DemoStylometryAdapter-v1 (Simulated)",
            "status": "completed",
            "is_demo": True,
            "detection_label": "inconclusive",
            "probability_score": 0.42,
            "confidence_level": "low",
            "signals": signals,
            "explanation": (
                "DEMO DATA: Simulated AI-text detection response generated because GPTZero/Sapling/OpenAI keys are absent. "
                "Do not treat this score as proof of human or AI authorship."
            ),
            "limitations": (
                "Simulated DEMO DATA. Configure GPTZERO_API_KEY, SAPLING_API_KEY, or OPENAI_API_KEY for live model analysis. "
                "AI text detectors must never be treated as definitive proof of authorship."
            ),
        }

    async def _detect_gptzero(self, text: str, api_key: str) -> Dict[str, Any]:
        headers = {"x-api-key": api_key, "Content-Type": "application/json"}
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                "https://api.gptzero.me/v2/predict/text",
                headers=headers,
                json={"document": text},
            )
            resp.raise_for_status()
            data = resp.json()

        doc = data.get("documents", [{}])[0]
        prob = float(doc.get("completely_generated_prob", 0.0))
        label = "likely_ai" if prob >= 0.7 else ("inconclusive" if prob >= 0.35 else "likely_human")
        conf = "moderate" if prob >= 0.8 or prob <= 0.2 else "low"
        return {
            "target_type": "text",
            "provider": "GPTZero",
            "model_name": data.get("version", "GPTZero v2"),
            "status": "completed",
            "is_demo": False,
            "detection_label": label,
            "probability_score": round(prob, 4),
            "confidence_level": conf,
            "signals": [
                f"GPTZero completely_generated_prob: {round(prob * 100, 1)}%",
                f"Average generated probability: {round(float(doc.get('average_generated_prob', prob)) * 100, 1)}%",
            ],
            "explanation": (
                f"GPTZero estimated a {round(prob * 100, 1)}% probability of AI generation. "
                "Statistical text detectors are indicative only and cannot prove authorship alone."
            ),
            "limitations": "AI text detectors can misclassify edited, translated, or non-native English writing.",
        }

    async def _detect_sapling(self, text: str, api_key: str) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                "https://api.sapling.ai/api/v1/aidetect",
                json={"key": api_key, "text": text},
            )
            resp.raise_for_status()
            data = resp.json()

        prob = float(data.get("score", 0.0))
        label = "likely_ai" if prob >= 0.7 else ("inconclusive" if prob >= 0.35 else "likely_human")
        return {
            "target_type": "text",
            "provider": "Sapling AI Detector",
            "model_name": "Sapling AI Detect v1",
            "status": "completed",
            "is_demo": False,
            "detection_label": label,
            "probability_score": round(prob, 4),
            "confidence_level": "moderate" if prob >= 0.8 or prob <= 0.2 else "low",
            "signals": [f"Sapling AI score: {round(prob * 100, 1)}%"],
            "explanation": f"Sapling AI detector scored this text at {round(prob * 100, 1)}% AI likelihood.",
            "limitations": "Detector output is probabilistic and must not be used as sole proof of authorship.",
        }

    async def _detect_openai(self, text: str, api_key: str, model: str) -> Dict[str, Any]:
        client = AsyncOpenAI(api_key=api_key)
        prompt = (
            "Assess stylistic and structural patterns in the following text to see if it exhibits typical LLM generation traits "
            "(excessive symmetry, generic transitions, hedging boilerplate) vs organic human authorship. "
            "Important: Never claim definitive proof of authorship.\n\n"
            f"Text:\n{text[:6000]}\n\n"
            "Return JSON with keys: detection_label ('likely_human'|'likely_ai'|'inconclusive'), "
            "probability_score (number 0-1 or null), confidence_level ('low'|'moderate'), "
            "signals (array of strings), explanation (string), limitations (string)."
        )
        resp = await client.chat.completions.create(
            model=model,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=450,
        )
        parsed = json.loads(resp.choices[0].message.content or "{}")
        return {
            "target_type": "text",
            "provider": "OpenAI Linguistic Stylometry",
            "model_name": model,
            "status": "completed",
            "is_demo": False,
            "detection_label": parsed.get("detection_label", "inconclusive"),
            "probability_score": parsed.get("probability_score"),
            "confidence_level": parsed.get("confidence_level", "low"),
            "signals": parsed.get("signals", []),
            "explanation": parsed.get("explanation", ""),
            "limitations": parsed.get(
                "limitations",
                "LLM stylistic review cannot definitively determine human vs AI authorship.",
            ),
        }

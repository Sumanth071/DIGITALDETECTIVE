import json
import re
import statistics
from typing import Any, Dict, List

import httpx
from openai import AsyncOpenAI

from app.core.config import get_settings


AI_CLICHE_PHRASES = (
    "it is important to note",
    "in conclusion",
    "furthermore",
    "moreover",
    "additionally",
    "delve into",
    "comprehensive overview",
    "testament to",
    "in today's digital",
    "landscape of",
    "crucial role",
    "underscores the importance",
    "noteworthy",
    "seamlessly",
    "tapestry",
)

SENSATIONAL_MARKERS = (
    "100% proven",
    "miracle cure",
    "secretly banned",
    "share before deleted",
    "shocking truth",
    "doctors hate",
    "breaking:",
    "guaranteed",
)


class TextAuthenticityService:
    """
    Text AI-Generation & Stylometric Assessment Service.
    Integrates GPTZero, Sapling, or OpenAI when configured, and always provides
    real quantitative stylometry (lexical diversity, burstiness, transition density,
    and sensationalism markers) rather than static placeholder scores.
    """

    async def analyze(self, text: str, demo_mode: bool = False) -> Dict[str, Any]:
        settings = get_settings()
        words = re.findall(r"\b\w+\b", text)
        word_count = len(words)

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
                "signals": [f"Text contains only {word_count} words; reliable AI-writing analysis needs at least 50 words."],
                "explanation": "This text is too short to reliably tell whether it was written by a person or an AI tool.",
                "limitations": "AI text detectors require longer samples (50–250+ words) and are never definitive proof of authorship.",
            }

        if settings.GPTZERO_API_KEY:
            try:
                return await self._detect_gptzero(text, settings.GPTZERO_API_KEY)
            except Exception:
                pass

        if settings.SAPLING_API_KEY:
            try:
                return await self._detect_sapling(text, settings.SAPLING_API_KEY)
            except Exception:
                pass

        if settings.OPENAI_API_KEY:
            try:
                return await self._detect_openai(text, settings.OPENAI_API_KEY, settings.OPENAI_TEXT_MODEL)
            except Exception:
                pass

        # Real Local Quantitative Stylometry Engine (runs on actual text properties, never fabricated)
        return self._run_local_stylometry(text, words)

    def _run_local_stylometry(self, text: str, words: List[str]) -> Dict[str, Any]:
        word_count = len(words)
        lower_text = text.lower()
        lower_words = [w.lower() for w in words]

        # 1. Lexical diversity (Type-Token Ratio)
        ttr = len(set(lower_words)) / max(1, word_count)

        # 2. Sentence length burstiness (std dev of sentence lengths)
        sentences = [s.strip() for s in re.split(r"[.!?]+", text) if len(s.strip()) > 3]
        sent_lengths = [len(re.findall(r"\b\w+\b", s)) for s in sentences] or [word_count]
        avg_sent_len = statistics.mean(sent_lengths)
        sent_std = statistics.pstdev(sent_lengths) if len(sent_lengths) > 1 else 0.0

        # 3. AI cliché / formulaic transition density
        cliche_hits = [p for p in AI_CLICHE_PHRASES if p in lower_text]

        # 4. Bigram repetition ratio
        bigrams = [f"{lower_words[i]} {lower_words[i+1]}" for i in range(len(lower_words) - 1)]
        bigram_uniq = len(set(bigrams)) / max(1, len(bigrams))

        # 5. Sensationalism / caps / exclamation markers (typical of human-written viral clickbait vs LLM prose)
        excl_count = text.count("!")
        caps_words = [w for w in words if len(w) >= 4 and w.isupper()]
        sensational_hits = [m for m in SENSATIONAL_MARKERS if m in lower_text]

        signals: List[str] = [
            f"Word count: {word_count} words across {len(sentences)} sentence(s) (average {avg_sent_len:.1f} words per sentence).",
            f"Vocabulary variety (Type-Token Ratio): {ttr:.2f} | Sentence length variation (burstiness): {sent_std:.1f}.",
        ]

        ai_score = 0.30
        if len(cliche_hits) >= 2:
            ai_score += 0.25
            signals.append(f"Contains multiple formulaic AI transition phrases: {', '.join(cliche_hits[:4])}.")
        elif len(cliche_hits) == 1:
            ai_score += 0.10
            signals.append(f"Contains a common formal transition phrase ('{cliche_hits[0]}').")

        if len(sent_lengths) >= 3 and sent_std < 3.5 and 13 <= avg_sent_len <= 26:
            ai_score += 0.16
            signals.append("Sentences have unusually uniform length, a pattern frequently seen in AI-generated text.")
        elif sent_std >= 7.0:
            ai_score -= 0.10
            signals.append("Sentence lengths vary naturally, which is more typical of human writing.")

        if bigram_uniq < 0.85 and word_count > 40:
            ai_score += 0.08
            signals.append("Repeated word-pair phrasing detected across paragraphs.")

        if sensational_hits or excl_count >= 2 or len(caps_words) >= 2:
            ai_score -= 0.10
            signals.append("Uses emotional, urgent, or all-caps phrasing typical of viral social posts rather than standard AI prose.")

        ai_score = max(0.08, min(0.88, round(ai_score, 4)))

        if ai_score >= 0.62:
            label = "likely_ai"
            conf = "low" if word_count < 60 else "moderate"
            explanation = (
                "Writing style checks show uniform sentence structure and formulaic transitions often associated with AI-written text. "
                "Because writing style alone is never definitive proof, focus on verifying the factual claims below."
            )
        elif ai_score <= 0.32:
            label = "likely_human"
            conf = "low" if word_count < 60 else "moderate"
            explanation = (
                "The phrasing, sentence-length variety, and tone look more like natural human writing than standard AI-generated text. "
                "Note that human-written text can still contain false or misleading claims."
            )
        else:
            label = "inconclusive"
            conf = "low"
            explanation = (
                "Writing style measurements fall in an overlapping middle range where human and AI writing look similar. "
                "Check the claim verification and source links below to judge factual accuracy."
            )

        return {
            "target_type": "text",
            "provider": "GeoTraceAI Stylometry Engine",
            "model_name": "Local Quantitative Stylometry (TTR + Burstiness + Phrase Profile)",
            "status": "completed",
            "is_demo": False,
            "detection_label": label,
            "probability_score": ai_score,
            "confidence_level": conf,
            "signals": signals,
            "explanation": explanation,
            "limitations": (
                "Statistical writing-style detectors are probabilistic guides only—edited human text or well-prompted AI text can look similar. "
                "Never treat any AI-text score as definitive proof of authorship."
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
                f"GPTZero AI-likelihood score: {round(prob * 100, 1)}%",
                f"Average sentence AI score: {round(float(doc.get('average_generated_prob', prob)) * 100, 1)}%",
            ],
            "explanation": (
                f"GPTZero estimated a {round(prob * 100, 1)}% likelihood that this text was generated by AI. "
                "Automated text detectors are helpful signals but cannot prove authorship by themselves."
            ),
            "limitations": "AI text detectors can misclassify edited, translated, or formal writing.",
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
            "explanation": f"Sapling AI detector estimated {round(prob * 100, 1)}% likelihood of AI generation.",
            "limitations": "Detector output is probabilistic and must not be used as sole proof of authorship.",
        }

    async def _detect_openai(self, text: str, api_key: str, model: str) -> Dict[str, Any]:
        client = AsyncOpenAI(api_key=api_key)
        prompt = (
            "Assess stylistic and structural patterns in the following text to see if it exhibits typical LLM generation traits "
            "(excessive symmetry, generic transitions, hedging boilerplate) vs organic human authorship. "
            "Important: Never claim definitive proof of authorship. Explain your conclusion in clear, plain English.\n\n"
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

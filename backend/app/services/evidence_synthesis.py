import json
from typing import Any, Dict, List, Optional

from openai import AsyncOpenAI

from app.core.config import get_settings


VERDICT_CATEGORIES = (
    "Likely Authentic",
    "Potentially Manipulated",
    "Likely AI-Generated",
    "Contextually Misleading",
    "Inconclusive",
)


class EvidenceSynthesisService:
    """
    AI Evidence Synthesis Service.
    Combines outputs from independent modules into a transparent verdict,
    explicitly separating detector scores from evidence-based confidence.
    """

    async def synthesize_image(
        self,
        metadata: Dict[str, Any],
        reverse_results: List[Dict[str, Any]],
        geo_result: Dict[str, Any],
        ai_result: Dict[str, Any],
        submitted_context: Optional[str],
        source_url: Optional[str],
    ) -> Dict[str, Any]:
        settings = get_settings()
        is_demo = bool(
            any(r.get("is_demo") for r in reverse_results)
            or geo_result.get("is_demo")
            or ai_result.get("is_demo")
        )

        # Deterministic check first for context mismatch rule:
        # "A genuine image used with a false caption should be identified as a possible context mismatch, not automatically labeled AI-generated."
        context_mismatch_found = any(r.get("context_mismatch") for r in reverse_results)

        if settings.OPENAI_API_KEY:
            try:
                return await self._synthesize_image_llm(
                    settings.OPENAI_API_KEY,
                    settings.OPENAI_TEXT_MODEL,
                    metadata,
                    reverse_results,
                    geo_result,
                    ai_result,
                    submitted_context,
                    source_url,
                    is_demo,
                )
            except Exception as exc:
                fallback = self._deterministic_image_synthesis(
                    metadata, reverse_results, geo_result, ai_result, submitted_context, is_demo, context_mismatch_found
                )
                fallback["limitations"].append(f"OpenAI synthesis fallback used due to error: {exc}")
                return fallback

        return self._deterministic_image_synthesis(
            metadata, reverse_results, geo_result, ai_result, submitted_context, is_demo, context_mismatch_found
        )

    async def synthesize_text(
        self,
        text_analysis: Dict[str, Any],
        ai_result: Dict[str, Any],
        claims: List[Dict[str, Any]],
        sources: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        settings = get_settings()
        is_demo = bool(text_analysis.get("is_demo") or ai_result.get("is_demo") or any(s.get("is_demo") for s in sources))

        if settings.OPENAI_API_KEY:
            try:
                return await self._synthesize_text_llm(
                    settings.OPENAI_API_KEY,
                    settings.OPENAI_TEXT_MODEL,
                    text_analysis,
                    ai_result,
                    claims,
                    sources,
                    is_demo,
                )
            except Exception as exc:
                fallback = self._deterministic_text_synthesis(text_analysis, ai_result, claims, sources, is_demo)
                fallback["limitations"].append(f"OpenAI synthesis fallback used due to error: {exc}")
                return fallback

        return self._deterministic_text_synthesis(text_analysis, ai_result, claims, sources, is_demo)

    async def _synthesize_image_llm(
        self,
        api_key: str,
        model: str,
        metadata: Dict[str, Any],
        reverse_results: List[Dict[str, Any]],
        geo_result: Dict[str, Any],
        ai_result: Dict[str, Any],
        submitted_context: Optional[str],
        source_url: Optional[str],
        is_demo: bool,
    ) -> Dict[str, Any]:
        evidence_bundle = {
            "submitted_context": submitted_context,
            "source_url": source_url,
            "metadata_summary": {
                "exif_present": metadata.get("exif_present"),
                "camera": f"{metadata.get('camera_make') or ''} {metadata.get('camera_model') or ''}".strip(),
                "software_used": metadata.get("software_used"),
                "captured_at": metadata.get("captured_at"),
                "inconsistencies": metadata.get("inconsistencies", []),
                "ela_score": metadata.get("ela_score"),
            },
            "reverse_image_search": [
                {
                    "provider": r.get("provider"),
                    "status": r.get("status"),
                    "is_demo": r.get("is_demo"),
                    "match_type": r.get("match_type"),
                    "page_title": r.get("page_title"),
                    "publication_date": r.get("publication_date"),
                    "context_mismatch": r.get("context_mismatch"),
                    "context_notes": r.get("context_notes"),
                }
                for r in reverse_results
            ],
            "geolocation": {
                "status": geo_result.get("status"),
                "is_demo": geo_result.get("is_demo"),
                "possible_country": geo_result.get("possible_country"),
                "possible_city": geo_result.get("possible_city"),
                "confidence_level": geo_result.get("confidence_level"),
                "visual_clues": geo_result.get("visual_clues", []),
            },
            "ai_detection": {
                "status": ai_result.get("status"),
                "is_demo": ai_result.get("is_demo"),
                "model_name": ai_result.get("model_name"),
                "detection_label": ai_result.get("detection_label"),
                "probability_score": ai_result.get("probability_score"),
                "signals": ai_result.get("signals", []),
            },
        }

        prompt = (
            "You are the Lead Synthesis Engine of Digital Detective. Combine the multimodal evidence below into an objective, "
            "transparent verification report.\n\n"
            "STRICT RULES:\n"
            "1. Choose `verdict_category` from EXACTLY: 'Likely Authentic', 'Potentially Manipulated', 'Likely AI-Generated', 'Contextually Misleading', 'Inconclusive'.\n"
            "2. If an authentic/real image is paired with a mismatched historical/contextual caption (`context_mismatch=true`), choose 'Contextually Misleading' — NOT 'Likely AI-Generated'.\n"
            "3. Never fabricate missing facts. If modules returned status='unavailable' or is_demo=true, explicitly list them in `missing_evidence` and `limitations`.\n"
            "4. Distinguish detector probability scores from overall evidence confidence. Do NOT compute an arbitrary average of unrelated model scores.\n"
            "5. Choose `confidence_level` from: 'High', 'Moderate', 'Low', 'Insufficient Evidence'.\n\n"
            f"Evidence:\n{json.dumps(evidence_bundle, indent=2)}\n\n"
            "Return JSON with keys: verdict_category, confidence_level, evidence_confidence_score (0-100 number or null), "
            "overall_assessment (string), supporting_evidence (array of strings), conflicting_evidence (array of strings), "
            "missing_evidence (array of strings), recommended_next_steps (array of strings), limitations (array of strings)."
        )

        client = AsyncOpenAI(api_key=api_key)
        resp = await client.chat.completions.create(
            model=model,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
            temperature=0.15,
            max_tokens=900,
        )
        parsed = json.loads(resp.choices[0].message.content or "{}")
        verdict = parsed.get("verdict_category", "Inconclusive")
        if verdict not in VERDICT_CATEGORIES:
            verdict = "Inconclusive"

        return {
            "verdict_category": verdict,
            "confidence_level": parsed.get("confidence_level", "Low"),
            "evidence_confidence_score": parsed.get("evidence_confidence_score"),
            "overall_assessment": parsed.get("overall_assessment", ""),
            "supporting_evidence": parsed.get("supporting_evidence", []),
            "conflicting_evidence": parsed.get("conflicting_evidence", []),
            "missing_evidence": parsed.get("missing_evidence", []),
            "recommended_next_steps": parsed.get("recommended_next_steps", []),
            "limitations": parsed.get("limitations", []),
            "synthesis_provider": f"OpenAI ({model})",
            "is_demo": is_demo,
        }

    async def _synthesize_text_llm(
        self,
        api_key: str,
        model: str,
        text_analysis: Dict[str, Any],
        ai_result: Dict[str, Any],
        claims: List[Dict[str, Any]],
        sources: List[Dict[str, Any]],
        is_demo: bool,
    ) -> Dict[str, Any]:
        evidence_bundle = {
            "word_count": text_analysis.get("word_count"),
            "article_url": text_analysis.get("article_url"),
            "contextual_analysis": text_analysis.get("contextual_analysis"),
            "contradictions_found": text_analysis.get("contradictions_found", []),
            "ai_text_detection": {
                "status": ai_result.get("status"),
                "is_demo": ai_result.get("is_demo"),
                "model_name": ai_result.get("model_name"),
                "detection_label": ai_result.get("detection_label"),
                "probability_score": ai_result.get("probability_score"),
            },
            "claims": claims,
            "sources_count": len(sources),
            "sources_summary": [
                {"title": s.get("title"), "domain": s.get("domain"), "stance": s.get("stance"), "is_demo": s.get("is_demo")}
                for s in sources[:8]
            ],
        }

        prompt = (
            "You are the Lead Synthesis Engine of Digital Detective. Produce a unified verification assessment for the text investigation.\n"
            "Rules:\n"
            "- Choose `verdict_category` from EXACTLY: 'Likely Authentic', 'Potentially Manipulated', 'Likely AI-Generated', 'Contextually Misleading', 'Inconclusive'.\n"
            "- NEVER treat an AI-text detector score as definitive proof of authorship.\n"
            "- Base confidence on corroborated claims and reliable sources, not arbitrary score averaging.\n\n"
            f"Evidence:\n{json.dumps(evidence_bundle, indent=2)}\n\n"
            "Return JSON with keys: verdict_category, confidence_level ('High'|'Moderate'|'Low'|'Insufficient Evidence'), "
            "evidence_confidence_score (0-100 number or null), overall_assessment, supporting_evidence (array), "
            "conflicting_evidence (array), missing_evidence (array), recommended_next_steps (array), limitations (array)."
        )
        client = AsyncOpenAI(api_key=api_key)
        resp = await client.chat.completions.create(
            model=model,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
            temperature=0.15,
            max_tokens=900,
        )
        parsed = json.loads(resp.choices[0].message.content or "{}")
        verdict = parsed.get("verdict_category", "Inconclusive")
        if verdict not in VERDICT_CATEGORIES:
            verdict = "Inconclusive"
        return {
            "verdict_category": verdict,
            "confidence_level": parsed.get("confidence_level", "Low"),
            "evidence_confidence_score": parsed.get("evidence_confidence_score"),
            "overall_assessment": parsed.get("overall_assessment", ""),
            "supporting_evidence": parsed.get("supporting_evidence", []),
            "conflicting_evidence": parsed.get("conflicting_evidence", []),
            "missing_evidence": parsed.get("missing_evidence", []),
            "recommended_next_steps": parsed.get("recommended_next_steps", []),
            "limitations": parsed.get("limitations", []),
            "synthesis_provider": f"OpenAI ({model})",
            "is_demo": is_demo,
        }

    def _deterministic_image_synthesis(
        self,
        metadata: Dict[str, Any],
        reverse_results: List[Dict[str, Any]],
        geo_result: Dict[str, Any],
        ai_result: Dict[str, Any],
        submitted_context: Optional[str],
        is_demo: bool,
        context_mismatch_found: bool,
    ) -> Dict[str, Any]:
        supporting: List[str] = []
        conflicting: List[str] = []
        missing: List[str] = []
        next_steps: List[str] = []
        limitations: List[str] = []

        # Metadata signals (always real)
        if metadata.get("exif_present"):
            cam = f"{metadata.get('camera_make') or ''} {metadata.get('camera_model') or ''}".strip()
            supporting.append(
                f"EXIF metadata present ({cam or 'device unspecified'}, captured: {metadata.get('captured_at') or 'unknown'})."
            )
        else:
            missing.append("Original camera EXIF metadata is absent or was stripped prior to upload.")

        for inc in metadata.get("inconsistencies", []):
            conflicting.append(f"Metadata signal: {inc}")

        # Reverse search
        unavailable_modules: List[str] = []
        if all(r.get("status") == "unavailable" for r in reverse_results):
            unavailable_modules.append("Reverse Image Search")
            missing.append("Reverse image search could not run (no Bing/SerpApi key configured).")
        elif context_mismatch_found:
            conflicting.append(
                "Reverse image search matched earlier appearance(s) whose title/date conflicts with the submitted context."
            )
        elif any(r.get("match_type") in ("exact", "visually_similar") for r in reverse_results):
            prefix = "[DEMO DATA] " if any(r.get("is_demo") for r in reverse_results) else ""
            supporting.append(f"{prefix}Reverse search returned prior or visually similar web appearances.")

        # Geolocation
        if geo_result.get("status") == "unavailable":
            unavailable_modules.append("Geolocation Estimation")
            missing.append("Visual geolocation could not run (no EXIF GPS and no OPENAI_API_KEY).")
        elif geo_result.get("coordinates_supported"):
            prefix = "[DEMO DATA] " if geo_result.get("is_demo") else ""
            supporting.append(
                f"{prefix}Geolocation evidence points toward {geo_result.get('possible_country') or 'resolved GPS coordinates'}."
            )
        else:
            missing.append("Insufficient unambiguous visual landmarks or signage to confirm exact geolocation.")

        # AI detection
        ai_label = ai_result.get("detection_label")
        if ai_result.get("status") == "unavailable":
            unavailable_modules.append("AI Image Detection")
            missing.append("Pixel-level AI image detection model was unavailable.")
        elif ai_label == "likely_ai":
            prefix = "[DEMO DATA] " if ai_result.get("is_demo") else ""
            conflicting.append(f"{prefix}AI image analysis flagged likely synthetic generation indicators.")
        elif ai_label == "potentially_manipulated":
            conflicting.append("Forensic analysis detected potential digital editing or manipulation signals.")
        elif ai_label == "likely_human":
            prefix = "[DEMO DATA] " if ai_result.get("is_demo") else ""
            supporting.append(f"{prefix}AI detector did not find strong synthetic generation artifacts.")

        # Evidence-based verdict selection (never averaging unrelated model scores!)
        has_ai_meta = any("AI generation software signature" in i for i in metadata.get("inconsistencies", []))
        if context_mismatch_found:
            verdict = "Contextually Misleading"
            confidence_level = "Low" if is_demo else "Moderate"
            evidence_score = None if is_demo else 68.0
            overall = (
                "Available evidence indicates a potential context mismatch: earlier web appearances conflict with the "
                "submitted claim or caption. Per verification standards, a real photograph repurposed with a false caption "
                "is classified as Contextually Misleading rather than AI-generated."
            )
        elif has_ai_meta or (ai_label == "likely_ai" and not ai_result.get("is_demo")):
            verdict = "Likely AI-Generated"
            confidence_level = "Moderate"
            evidence_score = 72.0 if has_ai_meta else (
                round(float(ai_result["probability_score"]) * 100, 1)
                if ai_result.get("probability_score") is not None
                else 65.0
            )
            overall = (
                "Metadata or live AI-detection analysis found strong indicators of synthetic image generation. "
                "Review the specific metadata chunks and model limitations before concluding."
            )
        elif any("editing software" in i.lower() for i in metadata.get("inconsistencies", [])) or ai_label == "potentially_manipulated":
            verdict = "Potentially Manipulated"
            confidence_level = "Low"
            evidence_score = None
            overall = (
                "Metadata indicates post-processing or editing software usage. Editing alone does not prove deceptive intent "
                "(e.g., routine cropping/color grading), so manual visual and source verification is recommended."
            )
        elif len(unavailable_modules) >= 2 or is_demo:
            verdict = "Inconclusive"
            confidence_level = "Insufficient Evidence" if len(unavailable_modules) >= 2 else "Low"
            evidence_score = None
            if is_demo:
                overall = (
                    "DEMO DATA SUMMARY: Local EXIF and ELA metadata inspection completed, while external AI/OSINT modules "
                    "ran in simulated DEMO MODE because live API keys are unconfigured. Configure live API keys in .env "
                    "before drawing real investigative conclusions."
                )
            else:
                overall = (
                    f"Investigation is Inconclusive because key external modules ({', '.join(unavailable_modules)}) "
                    "were unavailable without configured API credentials. No evidence was fabricated."
                )
        else:
            verdict = "Likely Authentic"
            confidence_level = "Moderate"
            evidence_score = 64.0
            overall = (
                "No metadata tampering, AI-generation signatures, or context mismatches were observed across completed checks."
            )

        if is_demo:
            limitations.append(
                "One or more modules returned simulated DEMO DATA because external API keys are not configured."
            )
        if unavailable_modules:
            limitations.append(f"Unavailable modules: {', '.join(unavailable_modules)}.")
        limitations.append(
            "Automated OSINT and forensic signals support human investigators and are not infallible proof."
        )

        next_steps.extend(
            [
                "Verify the earliest original publication source and compare timestamps with the claimed event.",
                "Cross-check visible weather, shadows, and signage against independent satellite/street-level imagery.",
                "Obtain original un-recompressed media files directly from the source when possible.",
            ]
        )

        return {
            "verdict_category": verdict,
            "confidence_level": confidence_level,
            "evidence_confidence_score": evidence_score,
            "overall_assessment": overall,
            "supporting_evidence": supporting,
            "conflicting_evidence": conflicting,
            "missing_evidence": missing,
            "recommended_next_steps": next_steps,
            "limitations": limitations,
            "synthesis_provider": "Deterministic Evidence Synthesizer" + (" [DEMO DATA]" if is_demo else ""),
            "is_demo": is_demo,
        }

    def _deterministic_text_synthesis(
        self,
        text_analysis: Dict[str, Any],
        ai_result: Dict[str, Any],
        claims: List[Dict[str, Any]],
        sources: List[Dict[str, Any]],
        is_demo: bool,
    ) -> Dict[str, Any]:
        supporting: List[str] = []
        conflicting: List[str] = []
        missing: List[str] = []
        limitations: List[str] = list(text_analysis.get("verification_limitations", []))

        contradicted_claims = [c for c in claims if c.get("verification_status") == "contradicted"]
        supported_claims = [c for c in claims if c.get("verification_status") == "supported"]
        unverified_claims = [c for c in claims if c.get("verification_status") in ("unverified", "unavailable")]

        if supported_claims:
            supporting.append(f"{len(supported_claims)} extracted claim(s) aligned with retrieved reference sources.")
        if contradicted_claims:
            conflicting.append(f"{len(contradicted_claims)} extracted claim(s) conflicted with reference sources.")
        for c_note in text_analysis.get("contradictions_found", []):
            conflicting.append(c_note)

        if unverified_claims:
            missing.append(f"{len(unverified_claims)} claim(s) remain unverified against independent primary sources.")
        if ai_result.get("status") == "unavailable":
            missing.append("AI-text detection model was unavailable (no GPTZero/Sapling/OpenAI key).")
        elif ai_result.get("detection_label") == "likely_ai":
            prefix = "[DEMO DATA] " if ai_result.get("is_demo") else ""
            conflicting.append(f"{prefix}AI text detector flagged potential synthetic text patterns (not proof of falsehood or authorship).")

        if contradicted_claims and not is_demo:
            verdict = "Contextually Misleading"
            confidence = "Moderate"
            score = 65.0
            overall = "One or more factual claims in the submitted text conflict with retrieved OSINT sources."
        elif ai_result.get("detection_label") == "likely_ai" and not ai_result.get("is_demo") and not supported_claims:
            verdict = "Likely AI-Generated"
            confidence = "Low"
            score = None
            overall = (
                "Text exhibits statistical patterns associated with AI generation, though AI-text detectors are probabilistic "
                "and do not determine factual accuracy."
            )
        elif supported_claims and not contradicted_claims and not is_demo:
            verdict = "Likely Authentic"
            confidence = "Moderate"
            score = 66.0
            overall = "Extracted factual claims were corroborated by retrieved web sources without identified contradictions."
        else:
            verdict = "Inconclusive"
            confidence = "Low" if is_demo else "Insufficient Evidence"
            score = None
            overall = (
                "DEMO DATA SUMMARY: Claims were segmented and paired with simulated placeholder checks because live web search "
                "and LLM APIs are unconfigured."
                if is_demo
                else "Insufficient external corroboration was available to confirm or refute the extracted claims."
            )

        limitations.append("AI-text detection scores are never treated as definitive proof of human or AI authorship.")
        return {
            "verdict_category": verdict,
            "confidence_level": confidence,
            "evidence_confidence_score": score,
            "overall_assessment": overall,
            "supporting_evidence": supporting,
            "conflicting_evidence": conflicting,
            "missing_evidence": missing,
            "recommended_next_steps": [
                "Locate primary institutional, scientific, or official records for each extracted statistical or event claim.",
                "Inspect the publication date and original author attribution of the submitted text.",
            ],
            "limitations": limitations,
            "synthesis_provider": "Deterministic Evidence Synthesizer" + (" [DEMO DATA]" if is_demo else ""),
            "is_demo": is_demo,
        }

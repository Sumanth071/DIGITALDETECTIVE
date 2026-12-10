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


def _friendly_location_answer(geo_result: Optional[Dict[str, Any]], content_type: str = "image") -> str:
    if content_type in ("text", "audio") and not geo_result:
        if content_type == "audio":
            return "Audio files do not normally carry GPS map pins, so a physical location cannot be identified from sound alone unless spoken clues or file metadata specify it."
        return "Text submissions do not contain GPS sensors; only locations named inside the text itself can be checked."
    if not geo_result:
        return "No location information was found in this file."
    if geo_result.get("coordinates_supported"):
        place = ", ".join(
            p
            for p in [
                geo_result.get("possible_city"),
                geo_result.get("possible_region"),
                geo_result.get("possible_country"),
            ]
            if p
        )
        lat = geo_result.get("latitude")
        lon = geo_result.get("longitude")
        if place:
            return (
                f"Yes — available location clues point to {place} "
                f"(coordinates: {lat:.4f}, {lon:.4f})."
                if isinstance(lat, (int, float)) and isinstance(lon, (int, float))
                else f"Yes — location evidence points to {place}."
            )
        return f"Yes — embedded GPS coordinates ({lat}, {lon}) were found in the file."
    if geo_result.get("possible_country") and "insufficient" not in str(geo_result.get("possible_country")).lower():
        place = ", ".join(
            p
            for p in [
                geo_result.get("possible_city"),
                geo_result.get("possible_region"),
                geo_result.get("possible_country"),
            ]
            if p
        )
        return f"Only a broad area could be narrowed down ({place}), without enough landmarks or GPS data for a street-level pin."
    return (
        "No — the location could not be identified. The file has no embedded GPS coordinates, and there were not enough "
        "unique landmarks or signs to pinpoint where it came from without guessing."
    )


def _friendly_confidence_explanation(confidence_level: str, score: Optional[float], missing_count: int) -> str:
    score_txt = f" ({round(score)} out of 100)" if isinstance(score, (int, float)) else ""
    if confidence_level == "High":
        return f"High Confidence{score_txt}: Multiple independent checks agreed with each other and gave clear, reliable evidence."
    if confidence_level == "Moderate":
        return (
            f"Moderate Confidence{score_txt}: Key checks produced useful real evidence, "
            + ("though a few optional external checks were unavailable." if missing_count else "with consistent findings across modules.")
        )
    if confidence_level == "Low":
        return (
            f"Low Confidence{score_txt}: Only limited clues were available inside the file (for example, camera tags may have been removed when shared online), "
            "so treat this result as an early indicator rather than final proof."
        )
    return "Insufficient Evidence: Not enough verifiable clues were present to lean one way or the other, and GeoTraceAI never guesses."


class EvidenceSynthesisService:
    """
    GeoTraceAI Evidence Synthesis Engine.
    Combines outputs from metadata, reverse search, context consistency, geolocation,
    AI/deepfake detection, and video/audio/text forensics into a unified verdict with
    clear plain-English explanations for non-technical readers.
    """

    async def synthesize_image(
        self,
        metadata: Dict[str, Any],
        reverse_results: List[Dict[str, Any]],
        geo_result: Dict[str, Any],
        ai_result: Dict[str, Any],
        submitted_context: Optional[str],
        source_url: Optional[str],
        context_consistency: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        settings = get_settings()
        is_demo = bool(
            any(r.get("is_demo") for r in reverse_results)
            or geo_result.get("is_demo")
            or ai_result.get("is_demo")
        )
        context_mismatch_found = any(r.get("context_mismatch") for r in reverse_results) or (
            (context_consistency or {}).get("overall_status") == "mismatch_detected"
        )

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
                    context_consistency,
                    is_demo,
                    context_mismatch_found,
                )
            except Exception as exc:
                fallback = self._deterministic_image_synthesis(
                    metadata,
                    reverse_results,
                    geo_result,
                    ai_result,
                    submitted_context,
                    context_consistency,
                    is_demo,
                    context_mismatch_found,
                )
                fallback["limitations"].append(f"LLM synthesis fallback used: {exc}")
                return fallback

        return self._deterministic_image_synthesis(
            metadata,
            reverse_results,
            geo_result,
            ai_result,
            submitted_context,
            context_consistency,
            is_demo,
            context_mismatch_found,
        )

    async def synthesize_video(
        self,
        media_forensics: Dict[str, Any],
        geo_result: Optional[Dict[str, Any]],
        ai_result: Dict[str, Any],
        context_consistency: Optional[Dict[str, Any]],
        submitted_context: Optional[str],
    ) -> Dict[str, Any]:
        supporting: List[str] = []
        conflicting: List[str] = []
        missing: List[str] = []
        limitations: List[str] = [
            "Container and metadata forensics inspect video structure, timestamps, encoders, and GPS tags; pixel-by-pixel deepfake scanning requires dedicated frame decoding."
        ]

        ai_label = ai_result.get("detection_label")
        has_ai_sig = ai_label == "likely_ai"
        is_reencoded = ai_label == "potentially_manipulated"
        mismatch_found = (context_consistency or {}).get("overall_status") == "mismatch_detected"

        if media_forensics.get("creation_time"):
            supporting.append(f"Original recording timestamp present: {media_forensics['creation_time']}.")
        else:
            missing.append("Original camera recording date/time was not found inside the video header.")

        if geo_result and geo_result.get("coordinates_supported"):
            place = ", ".join(p for p in [geo_result.get("possible_city"), geo_result.get("possible_country")] if p)
            supporting.append(f"Embedded video GPS location points to {place or 'valid coordinates'}.")
        else:
            missing.append("No embedded GPS coordinates were found in the video file.")

        for anom in media_forensics.get("anomalies", []):
            conflicting.append(anom)
        for mr in (context_consistency or {}).get("mismatch_reasons", []):
            conflicting.append(mr)
        for sc in (context_consistency or {}).get("supporting_checks", []):
            supporting.append(sc)

        if has_ai_sig:
            verdict = "Likely AI-Generated"
            confidence_level = "High"
            score = 84.0
            overall = (
                "The video file's metadata contains a signature from an AI video or face-swap generator. "
                "This strongly suggests the clip was created or altered using AI software."
            )
            auth_ans = "Likely AI-Generated — the file carries metadata tags linked to an AI video generation or deepfake tool."
            takeaway = "Do not treat this clip as an unedited real-world recording without verified original footage from a trusted source."
        elif mismatch_found:
            verdict = "Contextually Misleading"
            confidence_level = "Moderate"
            score = 71.0
            overall = (
                "The video's internal date, location, or details conflict with the caption or claim attached to it. "
                "Even if the video itself is real, it appears to be shared out of context."
            )
            auth_ans = "No AI generator tags were found, so the clip may be real footage—but it is paired with mismatched context."
            takeaway = "Check when and where this video was originally filmed before believing or sharing the accompanying claim."
        elif is_reencoded:
            verdict = "Potentially Manipulated"
            confidence_level = "Moderate"
            score = 58.0
            overall = (
                f"The video was re-saved or exported through editing/processing software ({media_forensics.get('encoder_software')}), "
                "which modified the original camera container. That can mean editing occurred, or simply that it was compressed for social media."
            )
            auth_ans = "Uncertain / Edited — the video was processed with editing or re-encoding software rather than coming straight from a camera."
            takeaway = "Ask for the original camera file or find an earlier trusted news upload to confirm nothing important was edited."
        elif ai_label == "likely_human" and supporting:
            verdict = "Likely Authentic"
            confidence_level = "Moderate"
            score = 74.0
            overall = (
                "The video has intact recording timestamps, location metadata, and no AI-generator or editing-software red flags."
            )
            auth_ans = "Likely Genuine — camera recording timestamps and container tags look consistent with a real recording."
            takeaway = "The technical file details look consistent, though you should still check the source's credibility."
        else:
            verdict = "Inconclusive"
            confidence_level = "Low"
            score = 42.0
            overall = (
                "No AI-video signatures were found, but original camera timestamps and GPS tags are missing from the file, "
                "so we cannot confirm authenticity from metadata alone."
            )
            auth_ans = "Inconclusive — no AI software tags were found, yet missing camera tags prevent full confirmation."
            takeaway = "Look for independent news coverage or the original uploader to verify where and when this clip was recorded."

        plain = {
            "headline": f"Verdict: {verdict} — {overall.split('.')[0]}.",
            "authenticity_answer": auth_ans,
            "location_answer": _friendly_location_answer(geo_result, "video"),
            "evidence_found_summary": (supporting + conflicting)[:6] or ["Basic video format and container properties were checked."],
            "reasoning_explanation": overall,
            "confidence_explanation": _friendly_confidence_explanation(confidence_level, score, len(missing)),
            "user_takeaway": takeaway,
        }

        return {
            "verdict_category": verdict,
            "confidence_level": confidence_level,
            "evidence_confidence_score": score,
            "overall_assessment": overall,
            "supporting_evidence": supporting,
            "conflicting_evidence": conflicting,
            "missing_evidence": missing,
            "recommended_next_steps": [
                "Request the original camera file before it was compressed or re-uploaded to social media.",
                "Verify who first published the video and whether the date/location matches local news reports.",
            ],
            "limitations": limitations,
            "plain_english_summary": plain,
            "synthesis_provider": "GeoTraceAI Multimodal Video Synthesizer",
            "is_demo": False,
        }

    async def synthesize_audio(
        self,
        media_forensics: Dict[str, Any],
        ai_result: Dict[str, Any],
        context_consistency: Optional[Dict[str, Any]],
        claims: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        supporting: List[str] = []
        conflicting: List[str] = []
        missing: List[str] = []
        limitations: List[str] = [
            "Compressed audio formats (MP3/M4A) remove subtle acoustic details; uncompressed WAV files yield stronger waveform measurements."
        ]

        ai_label = ai_result.get("detection_label")
        ai_prob = ai_result.get("probability_score")
        mismatch_found = (context_consistency or {}).get("overall_status") == "mismatch_detected"

        if ai_label == "likely_human":
            supporting.append("Audio waveform shows natural room-noise floor and organic human speech dynamics.")
        elif ai_label == "likely_ai":
            conflicting.append("Audio analysis detected synthetic speech signs (such as AI voice tags, digital-zero silence gaps, or frequency cutoff).")
        elif ai_label == "potentially_manipulated":
            conflicting.append("Acoustic checks detected possible editing software exports or sudden noise-floor splice jumps.")

        for anom in media_forensics.get("anomalies", []):
            if anom not in conflicting:
                conflicting.append(anom)
        for mr in (context_consistency or {}).get("mismatch_reasons", []):
            conflicting.append(mr)
        for sc in (context_consistency or {}).get("supporting_checks", []):
            supporting.append(sc)

        if not media_forensics.get("transcript"):
            missing.append("Spoken speech transcript was unavailable (configure OPENAI_API_KEY for automatic Whisper transcription).")

        if ai_label == "likely_ai":
            verdict = "Likely AI-Generated"
            confidence_level = "High" if (ai_prob or 0) >= 0.8 else "Moderate"
            score = round((ai_prob or 0.72) * 100, 1)
            overall = (
                "Acoustic and metadata checks found strong signs of AI-generated or cloned speech—such as AI voice software tags "
                "or unnaturally clean digital silence between phrases."
            )
            auth_ans = "Likely AI-Generated — sound and file checks indicate synthetic or cloned speech rather than a natural microphone recording."
            takeaway = "Be very cautious about treating this audio as a real person's voice without confirmation directly from the speaker."
        elif mismatch_found:
            verdict = "Contextually Misleading"
            confidence_level = "Moderate"
            score = 68.0
            overall = "The audio recording's metadata or timing conflicts with the story or caption accompanying it."
            auth_ans = "No clear AI-voice signs were found, but the audio appears to be presented with misleading context."
            takeaway = "Verify when and where this recording was actually made before sharing it."
        elif ai_label == "potentially_manipulated":
            verdict = "Potentially Manipulated"
            confidence_level = "Moderate"
            score = 61.0
            overall = "Waveform continuity or file software tags suggest this audio may have been cut, spliced, or edited."
            auth_ans = "Potentially Edited — signs of editing software or sudden acoustic jumps were found."
            takeaway = "Ask for the full unedited recording, as clipped or spliced audio can change what a speaker meant."
        elif ai_label == "likely_human":
            verdict = "Likely Authentic"
            confidence_level = "Moderate"
            score = 72.0
            overall = "Natural background room acoustics and speech variation align with a genuine human recording."
            auth_ans = "Likely Genuine — the sound profile looks consistent with a real recording rather than an AI voice generator."
            takeaway = "The sound profile looks natural, though verifying who recorded it and when is always good practice."
        else:
            verdict = "Inconclusive"
            confidence_level = "Low"
            score = 40.0
            overall = (
                "No AI voice generator tags were found, but compressed audio limits deep waveform inspection. "
                "Further source verification is recommended."
            )
            auth_ans = "Inconclusive — no obvious AI voice tags were found, but compressed audio hides fine waveform clues."
            takeaway = "Confirm the audio's origin through trusted reporting or an uncompressed original recording."

        plain = {
            "headline": f"Verdict: {verdict} — {overall.split('.')[0]}.",
            "authenticity_answer": auth_ans,
            "location_answer": _friendly_location_answer(None, "audio"),
            "evidence_found_summary": (supporting + conflicting)[:6] or ["Audio format, metadata tags, and signal metrics were analyzed."],
            "reasoning_explanation": overall,
            "confidence_explanation": _friendly_confidence_explanation(confidence_level, score, len(missing)),
            "user_takeaway": takeaway,
        }

        return {
            "verdict_category": verdict,
            "confidence_level": confidence_level,
            "evidence_confidence_score": score,
            "overall_assessment": overall,
            "supporting_evidence": supporting,
            "conflicting_evidence": conflicting,
            "missing_evidence": missing,
            "recommended_next_steps": [
                "Obtain the original uncompressed recording (WAV) or verify directly with the claimed speaker.",
                "Cross-check any quoted statements against official transcripts or reputable news archives.",
            ],
            "limitations": limitations,
            "plain_english_summary": plain,
            "synthesis_provider": "GeoTraceAI Multimodal Audio Synthesizer",
            "is_demo": False,
        }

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
                fallback["limitations"].append(f"OpenAI synthesis fallback used: {exc}")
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
        context_consistency: Optional[Dict[str, Any]],
        is_demo: bool,
        context_mismatch_found: bool,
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
            "context_consistency": context_consistency,
            "reverse_image_search": [
                {
                    "provider": r.get("provider"),
                    "status": r.get("status"),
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
                "possible_country": geo_result.get("possible_country"),
                "possible_city": geo_result.get("possible_city"),
                "coordinates_supported": geo_result.get("coordinates_supported"),
                "confidence_level": geo_result.get("confidence_level"),
                "visual_clues": geo_result.get("visual_clues", []),
            },
            "ai_detection": {
                "status": ai_result.get("status"),
                "model_name": ai_result.get("model_name"),
                "detection_label": ai_result.get("detection_label"),
                "probability_score": ai_result.get("probability_score"),
                "signals": ai_result.get("signals", []),
            },
        }

        prompt = (
            "You are the Lead Evidence Synthesis Engine of GeoTraceAI. Combine the multimodal evidence below into a clear, "
            "plain-English verification report that any non-technical person can easily understand.\n\n"
            "STRICT RULES:\n"
            "1. Choose `verdict_category` from EXACTLY: 'Likely Authentic', 'Potentially Manipulated', 'Likely AI-Generated', 'Contextually Misleading', 'Inconclusive'.\n"
            "2. If a real image is paired with a mismatched historical/contextual caption (`context_mismatch=true` or consistency mismatch), choose 'Contextually Misleading' — NOT 'Likely AI-Generated'.\n"
            "3. Never fabricate missing facts. Clearly list unavailable checks in `missing_evidence`.\n"
            "4. Choose `confidence_level` from: 'High', 'Moderate', 'Low', 'Insufficient Evidence'.\n"
            "5. Avoid technical jargon in `overall_assessment` and `plain_english_summary`.\n\n"
            f"Evidence:\n{json.dumps(evidence_bundle, indent=2)}\n\n"
            "Return JSON with keys: verdict_category, confidence_level, evidence_confidence_score (0-100 number or null), "
            "overall_assessment (string), supporting_evidence (array of strings), conflicting_evidence (array of strings), "
            "missing_evidence (array of strings), recommended_next_steps (array of strings), limitations (array of strings), "
            "plain_english_summary (object with keys: headline, authenticity_answer, location_answer, evidence_found_summary (array), reasoning_explanation, confidence_explanation, user_takeaway)."
        )

        client = AsyncOpenAI(api_key=api_key)
        resp = await client.chat.completions.create(
            model=model,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
            temperature=0.15,
            max_tokens=1100,
        )
        parsed = json.loads(resp.choices[0].message.content or "{}")
        verdict = parsed.get("verdict_category", "Inconclusive")
        if verdict not in VERDICT_CATEGORIES:
            verdict = "Inconclusive"
        if context_mismatch_found and verdict == "Likely Authentic":
            verdict = "Contextually Misleading"

        plain = parsed.get("plain_english_summary") or {}
        if not plain.get("location_answer"):
            plain["location_answer"] = _friendly_location_answer(geo_result, "image")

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
            "plain_english_summary": plain,
            "synthesis_provider": f"GeoTraceAI OpenAI Synthesizer ({model})",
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
                "model_name": ai_result.get("model_name"),
                "detection_label": ai_result.get("detection_label"),
                "probability_score": ai_result.get("probability_score"),
            },
            "claims": claims,
            "sources_summary": [
                {"title": s.get("title"), "domain": s.get("domain"), "stance": s.get("stance")}
                for s in sources[:8]
            ],
        }

        prompt = (
            "You are the Lead Evidence Synthesis Engine of GeoTraceAI. Produce a unified, plain-English verification assessment.\n"
            "Rules:\n"
            "- Choose `verdict_category` from EXACTLY: 'Likely Authentic', 'Potentially Manipulated', 'Likely AI-Generated', 'Contextually Misleading', 'Inconclusive'.\n"
            "- NEVER treat an AI-text detector score as definitive proof of authorship.\n"
            "- Write clearly so non-technical readers understand everything.\n\n"
            f"Evidence:\n{json.dumps(evidence_bundle, indent=2)}\n\n"
            "Return JSON with keys: verdict_category, confidence_level ('High'|'Moderate'|'Low'|'Insufficient Evidence'), "
            "evidence_confidence_score (0-100 number or null), overall_assessment, supporting_evidence (array), "
            "conflicting_evidence (array), missing_evidence (array), recommended_next_steps (array), limitations (array), "
            "plain_english_summary (object with headline, authenticity_answer, location_answer, evidence_found_summary (array), reasoning_explanation, confidence_explanation, user_takeaway)."
        )
        client = AsyncOpenAI(api_key=api_key)
        resp = await client.chat.completions.create(
            model=model,
            response_format={"type": "json_object"},
            messages=[{"role": "user", "content": prompt}],
            temperature=0.15,
            max_tokens=1000,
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
            "plain_english_summary": parsed.get("plain_english_summary") or {},
            "synthesis_provider": f"GeoTraceAI OpenAI Synthesizer ({model})",
            "is_demo": is_demo,
        }

    def _deterministic_image_synthesis(
        self,
        metadata: Dict[str, Any],
        reverse_results: List[Dict[str, Any]],
        geo_result: Dict[str, Any],
        ai_result: Dict[str, Any],
        submitted_context: Optional[str],
        context_consistency: Optional[Dict[str, Any]],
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
                f"Camera details found inside the file ({cam or 'camera tags present'}, taken: {metadata.get('captured_at') or 'date not recorded'})."
            )
        else:
            missing.append("Original camera details (EXIF tags) are missing—this happens often when photos are downloaded from social media or saved as screenshots.")

        for inc in metadata.get("inconsistencies", []):
            conflicting.append(f"File detail check: {inc}")

        # Context Consistency findings
        if context_consistency:
            for mr in context_consistency.get("mismatch_reasons", []):
                if mr not in conflicting:
                    conflicting.append(mr)
            for sc in context_consistency.get("supporting_checks", []):
                if sc not in supporting:
                    supporting.append(sc)

        # Reverse search
        unavailable_modules: List[str] = []
        if all(r.get("status") == "unavailable" for r in reverse_results):
            unavailable_modules.append("Reverse Image Search")
            missing.append("Live web reverse image search could not run (no Bing or SerpApi search key configured).")
        elif context_mismatch_found:
            msg = "An earlier online appearance or file date conflicts with the caption/claim attached to this image."
            if msg not in conflicting:
                conflicting.append(msg)
        elif any(r.get("match_type") in ("exact", "visually_similar") for r in reverse_results):
            supporting.append("Reference search found matching or related context online.")

        # Geolocation
        if geo_result.get("status") == "unavailable":
            unavailable_modules.append("Geolocation Estimation")
            missing.append("Location could not be verified (no GPS tags in the file and no AI Vision key configured).")
        elif geo_result.get("coordinates_supported"):
            place = ", ".join(p for p in [geo_result.get("possible_city"), geo_result.get("possible_country")] if p)
            supporting.append(
                f"Location evidence points to {place or 'embedded GPS coordinates'}."
            )
        else:
            missing.append("Not enough GPS data or recognizable landmarks to confirm where the photo was taken.")

        # AI detection
        ai_label = ai_result.get("detection_label")
        if ai_result.get("status") == "unavailable":
            unavailable_modules.append("AI Image Detection")
            missing.append("External pixel-level deepfake detection service was unavailable.")
        elif ai_label == "likely_ai":
            conflicting.append("Image forensics found indicators of AI image generation.")
        elif ai_label == "potentially_manipulated":
            conflicting.append("Compression and editing checks found signs that parts of the image may have been edited.")
        elif ai_label == "likely_human":
            supporting.append("Image compression, pixel noise, and camera details look consistent with a real photograph.")

        # Evidence-based verdict selection
        has_ai_meta = any("AI generation software signature" in i for i in metadata.get("inconsistencies", []))
        if context_mismatch_found:
            verdict = "Contextually Misleading"
            confidence_level = "Low" if is_demo else "Moderate"
            evidence_score = 62.0 if is_demo else 74.0
            overall = (
                "This image appears to be paired with a misleading or mismatched caption. "
                "Even if the photo itself is real, the date, location, or earlier web record does not match the story claimed alongside it."
            )
            auth_ans = (
                "The photo itself looks real (or shows no AI software tags), NOT AI-generated—but it is being used out of context."
                if ai_label != "likely_ai"
                else "Signs of AI generation AND caption mismatch were detected."
            )
            takeaway = "Do not rely on the caption attached to this image. Check when and where the photo originally appeared."
        elif has_ai_meta or (ai_label == "likely_ai" and not ai_result.get("is_demo")):
            verdict = "Likely AI-Generated"
            confidence_level = "High" if has_ai_meta else "Moderate"
            evidence_score = 86.0 if has_ai_meta else (
                round(float(ai_result["probability_score"]) * 100, 1)
                if ai_result.get("probability_score") is not None
                else 68.0
            )
            overall = (
                "Our checks found strong signs that this image was created by AI software rather than captured by a real camera."
            )
            auth_ans = "Likely AI-Generated — the file metadata or pixel patterns point to synthetic image generation."
            takeaway = "Treat this image as AI-created artwork or a synthetic visual, not as real photographic proof of an event."
        elif any("editing software" in i.lower() for i in metadata.get("inconsistencies", [])) or ai_label == "potentially_manipulated":
            verdict = "Potentially Manipulated"
            confidence_level = "Moderate"
            evidence_score = 60.0
            overall = (
                "File records or compression patterns show the image was modified in editing software (such as Photoshop) or unevenly compressed. "
                "Routine color edits happen innocently too, so check the original source."
            )
            auth_ans = "Potentially Edited — signs of photo-editing software or localized pixel changes were found."
            takeaway = "Verify whether edits were harmless touch-ups or changed important details in the scene."
        elif len(unavailable_modules) >= 2:
            verdict = "Inconclusive"
            confidence_level = "Insufficient Evidence"
            evidence_score = None
            overall = (
                f"There is not enough evidence to be certain because key external checks ({', '.join(unavailable_modules)}) could not run "
                "and the file did not contain enough clues on its own."
            )
            auth_ans = "Unclear — without camera tags or external AI/web checks, we cannot verify if this image is genuine or AI-generated."
            takeaway = "Look for the original uploader or trusted news coverage before assuming this image is real."
        elif ai_label == "likely_human" and metadata.get("exif_present"):
            verdict = "Likely Authentic"
            confidence_level = "Moderate" if unavailable_modules else "High"
            evidence_score = 76.0 if unavailable_modules else 86.0
            overall = (
                "Camera tags, compression balance, and pixel checks all look consistent with a genuine photograph, "
                "with no signs of AI generation or caption mismatches."
            )
            auth_ans = "Likely Genuine — the image shows real camera details and natural photographic pixel patterns."
            takeaway = "The photo's technical signals look authentic, though checking who originally shared it is always recommended."
        else:
            verdict = "Inconclusive"
            confidence_level = "Low"
            evidence_score = 44.0
            overall = (
                "Local pixel and compression checks did not spot obvious AI tags or tampering, "
                "but missing original camera details and unavailable web reverse search mean we cannot be completely sure."
            )
            auth_ans = "Unclear (Leans Neutral) — no AI tags were found, but key camera details were stripped before upload."
            takeaway = "Try obtaining the original unedited file or checking reputable news outlets for confirmation."

        if is_demo:
            limitations.append(
                "One or more external lookup adapters ran in demonstration mode because external API keys were not provided."
            )
        if unavailable_modules:
            limitations.append(f"Unavailable external modules: {', '.join(unavailable_modules)}.")
        limitations.append(
            "Automated forensics assist human judgment and should be paired with trusted primary reporting for critical decisions."
        )

        next_steps.extend(
            [
                "Check where this image first appeared online and compare its original date with the story being told.",
                "If a location is shown, compare street signs, buildings, or weather against satellite/street-level maps.",
                "Whenever possible, inspect the original file directly from the person who took it.",
            ]
        )

        plain_summary = {
            "headline": f"Verdict: {verdict} — {overall.split('.')[0]}.",
            "authenticity_answer": auth_ans,
            "location_answer": _friendly_location_answer(geo_result, "image"),
            "evidence_found_summary": (supporting + conflicting)[:6] or ["Local image file headers and pixel patterns were inspected."],
            "reasoning_explanation": overall,
            "confidence_explanation": _friendly_confidence_explanation(confidence_level, evidence_score, len(missing)),
            "user_takeaway": takeaway,
        }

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
            "plain_english_summary": plain_summary,
            "synthesis_provider": "GeoTraceAI Evidence Synthesizer" + (" [DEMO DATA]" if is_demo else ""),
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
            supporting.append(f"{len(supported_claims)} factual statement(s) matched independent reference sources.")
        if sources and not contradicted_claims:
            supporting.append(f"Found {len(sources)} reference link(s) related to the topics mentioned in the text.")
        if contradicted_claims:
            conflicting.append(f"{len(contradicted_claims)} claim(s) triggered contradiction or misinformation red flags.")
        for c_note in text_analysis.get("contradictions_found", []):
            if c_note not in conflicting:
                conflicting.append(c_note)

        if unverified_claims:
            missing.append(f"{len(unverified_claims)} statement(s) still need confirmation from official or primary records.")
        if ai_result.get("detection_label") == "likely_ai":
            conflicting.append("Writing style checks detected patterns commonly associated with AI-written text (not proof of falsehood).")
        elif ai_result.get("detection_label") == "likely_human":
            supporting.append("Writing style shows natural human variation rather than formulaic AI phrasing.")

        if contradicted_claims:
            verdict = "Contextually Misleading"
            confidence = "Moderate"
            score = 68.0
            overall = (
                "One or more claims in this text conflict with reference checks or use sensational, unproven phrasing "
                "typical of misleading posts."
            )
            auth_ans = (
                "Likely AI-Written" if ai_result.get("detection_label") == "likely_ai"
                else "Appears Human-Written, but contains misleading or unsubstantiated claims."
            )
            takeaway = "Do not share these claims as fact until you check primary scientific, government, or news records."
        elif ai_result.get("detection_label") == "likely_ai" and not supported_claims:
            verdict = "Likely AI-Generated"
            confidence = "Low"
            score = round(float(ai_result["probability_score"]) * 100, 1) if ai_result.get("probability_score") else 58.0
            overall = (
                "The writing style strongly resembles AI-generated text, though style checks alone cannot prove who wrote it or whether facts are true."
            )
            auth_ans = "Likely AI-Generated — sentence uniformity and transition phrases match typical AI writing patterns."
            takeaway = "Even well-written AI text can invent facts ('hallucinate'), so verify specific numbers and dates independently."
        elif supported_claims and not contradicted_claims:
            verdict = "Likely Authentic"
            confidence = "Moderate"
            score = 72.0
            overall = "The key factual statements extracted from the text align with retrieved reference sources without contradictions."
            auth_ans = "Appears Genuine — claims align with checked reference sources."
            takeaway = "The checked facts are consistent with available references, though checking the original primary report is good practice."
        else:
            verdict = "Inconclusive"
            confidence = "Low"
            score = 45.0 if sources else None
            overall = (
                "We extracted the main claims and checked writing style, but there were not enough independent primary sources "
                "to confirm or disprove every statement."
            )
            auth_ans = (
                "Writing style looks human, but factual accuracy could not be fully confirmed."
                if ai_result.get("detection_label") == "likely_human"
                else "Unclear — writing style falls in a neutral range and independent fact-checking sources were limited."
            )
            takeaway = "Use the extracted claims and reference links below to verify the facts with trusted primary news or official agencies."

        limitations.append("AI-text style scores are probabilistic indicators and never definitive proof of human or AI authorship.")

        plain_summary = {
            "headline": f"Verdict: {verdict} — {overall.split('.')[0]}.",
            "authenticity_answer": auth_ans,
            "location_answer": _friendly_location_answer(None, "text"),
            "evidence_found_summary": (supporting + conflicting)[:6] or ["Text claims and writing style patterns were analyzed."],
            "reasoning_explanation": overall,
            "confidence_explanation": _friendly_confidence_explanation(confidence, score, len(missing)),
            "user_takeaway": takeaway,
        }

        return {
            "verdict_category": verdict,
            "confidence_level": confidence,
            "evidence_confidence_score": score,
            "overall_assessment": overall,
            "supporting_evidence": supporting,
            "conflicting_evidence": conflicting,
            "missing_evidence": missing,
            "recommended_next_steps": [
                "Look up official, scientific, or primary news sources for each specific claim listed.",
                "Check the original publication date and who originally posted the statement.",
            ],
            "limitations": limitations,
            "plain_english_summary": plain_summary,
            "synthesis_provider": "GeoTraceAI Text Evidence Synthesizer",
            "is_demo": is_demo,
        }

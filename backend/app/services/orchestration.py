import asyncio
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.models import (
    AIDetectionResult,
    ContextConsistencyResult,
    EvidenceSource,
    ExtractedClaim,
    FinalReport,
    GeolocationResult,
    ImageMetadata,
    Investigation,
    MediaForensicsResult,
    ReverseSearchResult,
    TextAnalysisResult,
    UploadedMedia,
)
from app.services.audio_forensics import AudioForensicsService
from app.services.claim_extraction import ClaimExtractionService
from app.services.context_consistency import ContextConsistencyService
from app.services.evidence_synthesis import EvidenceSynthesisService
from app.services.geolocation_service import GeoLocationService
from app.services.image_authenticity import ImageAuthenticityService
from app.services.metadata_service import ImageMetadataService
from app.services.reverse_image_search import ReverseImageSearchService
from app.services.text_authenticity import TextAuthenticityService
from app.services.video_forensics import VideoForensicsService


IMAGE_STAGE_KEYS = [
    "upload",
    "metadata",
    "reverse_search",
    "geolocation",
    "ai_detection",
    "synthesis",
    "report",
]

VIDEO_STAGE_KEYS = [
    "upload",
    "container_forensics",
    "geolocation",
    "deepfake_analysis",
    "context_check",
    "synthesis",
    "report",
]

AUDIO_STAGE_KEYS = [
    "upload",
    "signal_forensics",
    "transcription",
    "voice_ai_detection",
    "context_check",
    "synthesis",
    "report",
]

TEXT_STAGE_KEYS = [
    "intake",
    "ai_detection",
    "claim_extraction",
    "source_discovery",
    "contextual_analysis",
    "synthesis",
    "report",
]


def initial_stages(content_type: str) -> Dict[str, str]:
    if content_type == "image":
        keys = IMAGE_STAGE_KEYS
    elif content_type == "video":
        keys = VIDEO_STAGE_KEYS
    elif content_type == "audio":
        keys = AUDIO_STAGE_KEYS
    else:
        keys = TEXT_STAGE_KEYS
    stages = {k: "pending" for k in keys}
    stages[keys[0]] = "completed"
    return stages


class OrchestrationEngine:
    """
    GeoTraceAI Central AI & OSINT Orchestration Engine.
    Coordinates Image, Video, Audio, and Text verification pipelines, persists
    structured forensic findings, checks media-context consistency, and synthesizes
    a plain-English final report.
    """

    def __init__(self) -> None:
        self.metadata_service = ImageMetadataService()
        self.reverse_search_service = ReverseImageSearchService()
        self.geolocation_service = GeoLocationService()
        self.image_auth_service = ImageAuthenticityService()
        self.video_service = VideoForensicsService()
        self.audio_service = AudioForensicsService()
        self.context_service = ContextConsistencyService()
        self.text_auth_service = TextAuthenticityService()
        self.claim_service = ClaimExtractionService()
        self.synthesis_service = EvidenceSynthesisService()

    def _update_stage(
        self,
        db: Session,
        investigation: Investigation,
        stage_name: str,
        stage_status: str,
        progress: int,
        overall_status: str = "processing",
    ) -> None:
        stages = dict(investigation.stages_status or {})
        stages[stage_name] = stage_status
        investigation.stages_status = stages
        investigation.current_stage = stage_name
        investigation.progress_percent = progress
        investigation.status = overall_status
        db.commit()
        db.refresh(investigation)

    async def run_image_pipeline(self, investigation_id: UUID, demo_mode: bool) -> None:
        db = SessionLocal()
        try:
            inv = db.query(Investigation).filter(Investigation.id == investigation_id).first()
            if not inv or not inv.uploaded_media:
                return

            media: UploadedMedia = inv.uploaded_media

            # STEP 1: Metadata & Spatial ELA Forensics
            self._update_stage(db, inv, "metadata", "in_progress", 18)
            meta = self.metadata_service.analyze(media.file_path)
            media.width = meta.get("width")
            media.height = meta.get("height")

            db.add(
                ImageMetadata(
                    investigation_id=inv.id,
                    exif_present=meta["exif_present"],
                    camera_make=meta["camera_make"],
                    camera_model=meta["camera_model"],
                    software_used=meta["software_used"],
                    captured_at=meta["captured_at"],
                    gps_latitude=meta["gps_latitude"],
                    gps_longitude=meta["gps_longitude"],
                    gps_altitude=meta["gps_altitude"],
                    inconsistencies=meta["inconsistencies"],
                    raw_exif=meta["raw_exif"],
                    forensic_notes=meta["forensic_notes"],
                    ela_score=meta["ela_score"],
                )
            )
            self._update_stage(db, inv, "metadata", "completed", 32)

            # STEPS 2, 3, 4: Parallel Reverse Search, Geolocation, AI/Deepfake Detection, and Source URL check
            self._update_stage(db, inv, "reverse_search", "in_progress", 42)
            stages = dict(inv.stages_status or {})
            stages["geolocation"] = "in_progress"
            stages["ai_detection"] = "in_progress"
            inv.stages_status = stages
            db.commit()

            reverse_task = self.reverse_search_service.search(
                file_path=media.file_path,
                sha256_hash=media.sha256_hash,
                source_url=inv.source_url,
                submitted_context=inv.submitted_context,
                demo_mode=demo_mode,
                dhash=meta.get("dhash"),
            )
            geo_task = self.geolocation_service.estimate(
                file_path=media.file_path,
                metadata=meta,
                submitted_context=inv.submitted_context,
                demo_mode=demo_mode,
            )
            ai_task = self.image_auth_service.analyze(
                file_path=media.file_path,
                metadata=meta,
                demo_mode=demo_mode,
            )
            url_task = self.context_service.inspect_source_url(inv.source_url)

            reverse_results, geo_result, ai_result, source_page_info = await asyncio.gather(
                reverse_task, geo_task, ai_task, url_task
            )

            for r in reverse_results:
                db.add(
                    ReverseSearchResult(
                        investigation_id=inv.id,
                        provider=r["provider"],
                        status=r["status"],
                        is_demo=r["is_demo"],
                        match_type=r["match_type"],
                        source_url=r.get("source_url"),
                        page_title=r.get("page_title"),
                        domain=r.get("domain"),
                        publication_date=r.get("publication_date"),
                        similarity_score=r.get("similarity_score"),
                        context_mismatch=r.get("context_mismatch", False),
                        context_notes=r.get("context_notes"),
                        thumbnail_url=r.get("thumbnail_url"),
                        raw_payload=r.get("raw_payload", {}),
                    )
                )

            db.add(
                GeolocationResult(
                    investigation_id=inv.id,
                    provider=geo_result["provider"],
                    status=geo_result["status"],
                    is_demo=geo_result["is_demo"],
                    possible_country=geo_result.get("possible_country"),
                    possible_region=geo_result.get("possible_region"),
                    possible_city=geo_result.get("possible_city"),
                    latitude=geo_result.get("latitude"),
                    longitude=geo_result.get("longitude"),
                    coordinates_supported=geo_result.get("coordinates_supported", False),
                    confidence_level=geo_result.get("confidence_level", "insufficient"),
                    confidence_score=geo_result.get("confidence_score"),
                    visual_clues=geo_result.get("visual_clues", []),
                    alternative_possibilities=geo_result.get("alternative_possibilities", []),
                    reasoning=geo_result.get("reasoning"),
                    limitations=geo_result.get("limitations"),
                )
            )

            db.add(
                AIDetectionResult(
                    investigation_id=inv.id,
                    target_type="image",
                    provider=ai_result["provider"],
                    model_name=ai_result["model_name"],
                    status=ai_result["status"],
                    is_demo=ai_result["is_demo"],
                    detection_label=ai_result["detection_label"],
                    probability_score=ai_result.get("probability_score"),
                    confidence_level=ai_result["confidence_level"],
                    signals=ai_result.get("signals", []),
                    explanation=ai_result.get("explanation"),
                    limitations=ai_result.get("limitations"),
                )
            )

            # Image-Text Consistency & Out-of-Context Detection
            consistency = await self.context_service.evaluate(
                media_kind="image",
                file_path=media.file_path,
                metadata=meta,
                geo_result=geo_result,
                reverse_results=reverse_results,
                ai_result=ai_result,
                submitted_context=inv.submitted_context,
                source_url=inv.source_url,
                source_page_info=source_page_info,
            )
            db.add(
                ContextConsistencyResult(
                    investigation_id=inv.id,
                    overall_status=consistency["overall_status"],
                    consistency_score=consistency.get("consistency_score"),
                    temporal_match=consistency["temporal_match"],
                    geographic_match=consistency["geographic_match"],
                    scene_match=consistency["scene_match"],
                    source_url_verified=consistency["source_url_verified"],
                    mismatch_reasons=consistency["mismatch_reasons"],
                    supporting_checks=consistency["supporting_checks"],
                    plain_english_explanation=consistency.get("plain_english_explanation"),
                )
            )

            stages = dict(inv.stages_status or {})
            stages["reverse_search"] = "completed"
            stages["geolocation"] = "completed"
            stages["ai_detection"] = "completed"
            inv.stages_status = stages
            inv.current_stage = "synthesis"
            inv.progress_percent = 78
            db.commit()

            # STEP 5: Evidence Synthesis
            self._update_stage(db, inv, "synthesis", "in_progress", 85)
            synthesis = await self.synthesis_service.synthesize_image(
                metadata=meta,
                reverse_results=reverse_results,
                geo_result=geo_result,
                ai_result=ai_result,
                submitted_context=inv.submitted_context,
                source_url=inv.source_url,
                context_consistency=consistency,
            )

            db.add(
                FinalReport(
                    investigation_id=inv.id,
                    verdict_category=synthesis["verdict_category"],
                    confidence_level=synthesis["confidence_level"],
                    evidence_confidence_score=synthesis.get("evidence_confidence_score"),
                    overall_assessment=synthesis["overall_assessment"],
                    supporting_evidence=synthesis["supporting_evidence"],
                    conflicting_evidence=synthesis["conflicting_evidence"],
                    missing_evidence=synthesis["missing_evidence"],
                    recommended_next_steps=synthesis["recommended_next_steps"],
                    limitations=synthesis["limitations"],
                    plain_english_summary=synthesis.get("plain_english_summary"),
                    synthesis_provider=synthesis["synthesis_provider"],
                    is_demo=synthesis["is_demo"],
                )
            )
            inv.is_demo_data = bool(synthesis["is_demo"])

            stages = dict(inv.stages_status or {})
            stages["synthesis"] = "completed"
            stages["report"] = "completed"
            inv.stages_status = stages
            inv.current_stage = "report"
            inv.progress_percent = 100
            inv.status = "completed"
            db.commit()
        except Exception as exc:
            inv = db.query(Investigation).filter(Investigation.id == investigation_id).first()
            if inv:
                inv.status = "failed"
                inv.error_message = str(exc)
                db.commit()
        finally:
            db.close()

    async def run_video_pipeline(self, investigation_id: UUID, demo_mode: bool) -> None:
        db = SessionLocal()
        try:
            inv = db.query(Investigation).filter(Investigation.id == investigation_id).first()
            if not inv or not inv.uploaded_media:
                return
            media: UploadedMedia = inv.uploaded_media

            self._update_stage(db, inv, "container_forensics", "in_progress", 25)
            vid_res = self.video_service.analyze(media.file_path)
            media.width = vid_res.get("width")
            media.height = vid_res.get("height")

            db.add(
                MediaForensicsResult(
                    investigation_id=inv.id,
                    media_kind="video",
                    container_format=vid_res["container_format"],
                    duration_seconds=vid_res.get("duration_seconds"),
                    codec=vid_res.get("codec"),
                    sample_rate=vid_res.get("sample_rate"),
                    channels=vid_res.get("channels"),
                    bitrate_kbps=vid_res.get("bitrate_kbps"),
                    frame_rate=vid_res.get("frame_rate"),
                    width=vid_res.get("width"),
                    height=vid_res.get("height"),
                    encoder_software=vid_res.get("encoder_software"),
                    creation_time=vid_res.get("creation_time"),
                    gps_latitude=vid_res.get("gps_latitude"),
                    gps_longitude=vid_res.get("gps_longitude"),
                    acoustic_metrics=vid_res.get("acoustic_metrics", {}),
                    visual_temporal_metrics=vid_res.get("visual_temporal_metrics", {}),
                    transcript=vid_res.get("transcript"),
                    anomalies=vid_res.get("anomalies", []),
                    raw_metadata=vid_res.get("raw_metadata", {}),
                    forensic_summary=vid_res.get("forensic_summary"),
                    is_demo=False,
                )
            )
            self._update_stage(db, inv, "container_forensics", "completed", 45)

            # Geolocation from embedded QuickTime GPS + Source URL check
            self._update_stage(db, inv, "geolocation", "in_progress", 58)
            geo_meta = {
                "gps_latitude": vid_res.get("gps_latitude"),
                "gps_longitude": vid_res.get("gps_longitude"),
                "camera_make": vid_res.get("encoder_software"),
            }
            geo_result = await self.geolocation_service.estimate(
                file_path=media.file_path,
                metadata=geo_meta,
                submitted_context=inv.submitted_context,
                demo_mode=False,
            ) if (vid_res.get("gps_latitude") is not None) else {
                "provider": "Video Container GPS Inspector",
                "status": "completed",
                "is_demo": False,
                "possible_country": None,
                "possible_region": None,
                "possible_city": None,
                "latitude": None,
                "longitude": None,
                "coordinates_supported": False,
                "confidence_level": "insufficient",
                "confidence_score": None,
                "visual_clues": ["No embedded QuickTime/MP4 GPS tags found in video container."],
                "alternative_possibilities": ["Social platforms strip video GPS tags upon upload."],
                "reasoning": "The video file does not contain embedded GPS location metadata.",
                "limitations": "Without GPS metadata, location cannot be determined automatically from the video container.",
            }
            db.add(
                GeolocationResult(
                    investigation_id=inv.id,
                    provider=geo_result["provider"],
                    status=geo_result["status"],
                    is_demo=False,
                    possible_country=geo_result.get("possible_country"),
                    possible_region=geo_result.get("possible_region"),
                    possible_city=geo_result.get("possible_city"),
                    latitude=geo_result.get("latitude"),
                    longitude=geo_result.get("longitude"),
                    coordinates_supported=geo_result.get("coordinates_supported", False),
                    confidence_level=geo_result.get("confidence_level", "insufficient"),
                    confidence_score=geo_result.get("confidence_score"),
                    visual_clues=geo_result.get("visual_clues", []),
                    alternative_possibilities=geo_result.get("alternative_possibilities", []),
                    reasoning=geo_result.get("reasoning"),
                    limitations=geo_result.get("limitations"),
                )
            )

            ai_res = vid_res["ai_detection"]
            db.add(
                AIDetectionResult(
                    investigation_id=inv.id,
                    target_type="video",
                    provider=ai_res["provider"],
                    model_name=ai_res["model_name"],
                    status=ai_res["status"],
                    is_demo=False,
                    detection_label=ai_res["detection_label"],
                    probability_score=ai_res.get("probability_score"),
                    confidence_level=ai_res["confidence_level"],
                    signals=ai_res.get("signals", []),
                    explanation=ai_res.get("explanation"),
                    limitations=ai_res.get("limitations"),
                )
            )

            source_page_info = await self.context_service.inspect_source_url(inv.source_url)
            consistency = await self.context_service.evaluate(
                media_kind="video",
                file_path=None,
                metadata=vid_res,
                geo_result=geo_result,
                reverse_results=[],
                ai_result=ai_res,
                submitted_context=inv.submitted_context,
                source_url=inv.source_url,
                source_page_info=source_page_info,
            )
            db.add(
                ContextConsistencyResult(
                    investigation_id=inv.id,
                    overall_status=consistency["overall_status"],
                    consistency_score=consistency.get("consistency_score"),
                    temporal_match=consistency["temporal_match"],
                    geographic_match=consistency["geographic_match"],
                    scene_match=consistency["scene_match"],
                    source_url_verified=consistency["source_url_verified"],
                    mismatch_reasons=consistency["mismatch_reasons"],
                    supporting_checks=consistency["supporting_checks"],
                    plain_english_explanation=consistency.get("plain_english_explanation"),
                )
            )

            stages = dict(inv.stages_status or {})
            stages["geolocation"] = "completed"
            stages["deepfake_analysis"] = "completed"
            stages["context_check"] = "completed"
            inv.stages_status = stages
            inv.current_stage = "synthesis"
            inv.progress_percent = 80
            db.commit()

            synthesis = await self.synthesis_service.synthesize_video(
                media_forensics=vid_res,
                geo_result=geo_result,
                ai_result=ai_res,
                context_consistency=consistency,
                submitted_context=inv.submitted_context,
            )
            db.add(
                FinalReport(
                    investigation_id=inv.id,
                    verdict_category=synthesis["verdict_category"],
                    confidence_level=synthesis["confidence_level"],
                    evidence_confidence_score=synthesis.get("evidence_confidence_score"),
                    overall_assessment=synthesis["overall_assessment"],
                    supporting_evidence=synthesis["supporting_evidence"],
                    conflicting_evidence=synthesis["conflicting_evidence"],
                    missing_evidence=synthesis["missing_evidence"],
                    recommended_next_steps=synthesis["recommended_next_steps"],
                    limitations=synthesis["limitations"],
                    plain_english_summary=synthesis.get("plain_english_summary"),
                    synthesis_provider=synthesis["synthesis_provider"],
                    is_demo=False,
                )
            )
            inv.is_demo_data = False
            stages = dict(inv.stages_status or {})
            stages["synthesis"] = "completed"
            stages["report"] = "completed"
            inv.stages_status = stages
            inv.current_stage = "report"
            inv.progress_percent = 100
            inv.status = "completed"
            db.commit()
        except Exception as exc:
            inv = db.query(Investigation).filter(Investigation.id == investigation_id).first()
            if inv:
                inv.status = "failed"
                inv.error_message = str(exc)
                db.commit()
        finally:
            db.close()

    async def run_audio_pipeline(self, investigation_id: UUID, demo_mode: bool) -> None:
        db = SessionLocal()
        try:
            inv = db.query(Investigation).filter(Investigation.id == investigation_id).first()
            if not inv or not inv.uploaded_media:
                return
            media: UploadedMedia = inv.uploaded_media

            self._update_stage(db, inv, "signal_forensics", "in_progress", 25)
            aud_res = await self.audio_service.analyze(media.file_path)

            db.add(
                MediaForensicsResult(
                    investigation_id=inv.id,
                    media_kind="audio",
                    container_format=aud_res["container_format"],
                    duration_seconds=aud_res.get("duration_seconds"),
                    codec=aud_res.get("codec"),
                    sample_rate=aud_res.get("sample_rate"),
                    channels=aud_res.get("channels"),
                    bitrate_kbps=aud_res.get("bitrate_kbps"),
                    frame_rate=None,
                    width=None,
                    height=None,
                    encoder_software=aud_res.get("encoder_software"),
                    creation_time=aud_res.get("creation_time"),
                    gps_latitude=None,
                    gps_longitude=None,
                    acoustic_metrics=aud_res.get("acoustic_metrics", {}),
                    visual_temporal_metrics={},
                    transcript=aud_res.get("transcript"),
                    anomalies=aud_res.get("anomalies", []),
                    raw_metadata=aud_res.get("raw_metadata", {}),
                    forensic_summary=aud_res.get("forensic_summary"),
                    is_demo=False,
                )
            )
            self._update_stage(db, inv, "signal_forensics", "completed", 50)

            ai_res = aud_res["ai_detection"]
            db.add(
                AIDetectionResult(
                    investigation_id=inv.id,
                    target_type="audio",
                    provider=ai_res["provider"],
                    model_name=ai_res["model_name"],
                    status=ai_res["status"],
                    is_demo=False,
                    detection_label=ai_res["detection_label"],
                    probability_score=ai_res.get("probability_score"),
                    confidence_level=ai_res["confidence_level"],
                    signals=ai_res.get("signals", []),
                    explanation=ai_res.get("explanation"),
                    limitations=ai_res.get("limitations"),
                )
            )

            # Optional claim extraction on transcript if Whisper ran
            claims_list: List[Dict[str, Any]] = []
            if aud_res.get("transcript"):
                claim_bundle = await self.claim_service.analyze_claims_and_sources(
                    text=aud_res["transcript"],
                    article_url=inv.source_url,
                    context=inv.submitted_context,
                    demo_mode=demo_mode,
                )
                claims_list = claim_bundle.get("claims", [])
                for c in claims_list:
                    db.add(
                        ExtractedClaim(
                            investigation_id=inv.id,
                            claim_text=c["claim_text"],
                            claim_type=c["claim_type"],
                            verification_status=c["verification_status"],
                            confidence_level=c["confidence_level"],
                            supporting_notes=c.get("supporting_notes"),
                            contradicting_notes=c.get("contradicting_notes"),
                            is_demo=False,
                        )
                    )

            source_page_info = await self.context_service.inspect_source_url(inv.source_url)
            consistency = await self.context_service.evaluate(
                media_kind="audio",
                file_path=None,
                metadata=aud_res,
                geo_result=None,
                reverse_results=[],
                ai_result=ai_res,
                submitted_context=inv.submitted_context,
                source_url=inv.source_url,
                source_page_info=source_page_info,
            )
            db.add(
                ContextConsistencyResult(
                    investigation_id=inv.id,
                    overall_status=consistency["overall_status"],
                    consistency_score=consistency.get("consistency_score"),
                    temporal_match=consistency["temporal_match"],
                    geographic_match=consistency["geographic_match"],
                    scene_match=consistency["scene_match"],
                    source_url_verified=consistency["source_url_verified"],
                    mismatch_reasons=consistency["mismatch_reasons"],
                    supporting_checks=consistency["supporting_checks"],
                    plain_english_explanation=consistency.get("plain_english_explanation"),
                )
            )

            stages = dict(inv.stages_status or {})
            stages["transcription"] = "completed"
            stages["voice_ai_detection"] = "completed"
            stages["context_check"] = "completed"
            inv.stages_status = stages
            inv.current_stage = "synthesis"
            inv.progress_percent = 80
            db.commit()

            synthesis = await self.synthesis_service.synthesize_audio(
                media_forensics=aud_res,
                ai_result=ai_res,
                context_consistency=consistency,
                claims=claims_list,
            )
            db.add(
                FinalReport(
                    investigation_id=inv.id,
                    verdict_category=synthesis["verdict_category"],
                    confidence_level=synthesis["confidence_level"],
                    evidence_confidence_score=synthesis.get("evidence_confidence_score"),
                    overall_assessment=synthesis["overall_assessment"],
                    supporting_evidence=synthesis["supporting_evidence"],
                    conflicting_evidence=synthesis["conflicting_evidence"],
                    missing_evidence=synthesis["missing_evidence"],
                    recommended_next_steps=synthesis["recommended_next_steps"],
                    limitations=synthesis["limitations"],
                    plain_english_summary=synthesis.get("plain_english_summary"),
                    synthesis_provider=synthesis["synthesis_provider"],
                    is_demo=False,
                )
            )
            inv.is_demo_data = False
            stages = dict(inv.stages_status or {})
            stages["synthesis"] = "completed"
            stages["report"] = "completed"
            inv.stages_status = stages
            inv.current_stage = "report"
            inv.progress_percent = 100
            inv.status = "completed"
            db.commit()
        except Exception as exc:
            inv = db.query(Investigation).filter(Investigation.id == investigation_id).first()
            if inv:
                inv.status = "failed"
                inv.error_message = str(exc)
                db.commit()
        finally:
            db.close()

    async def run_text_pipeline(
        self,
        investigation_id: UUID,
        submitted_text: Optional[str],
        article_url: Optional[str],
        demo_mode: bool,
    ) -> None:
        db = SessionLocal()
        try:
            inv = db.query(Investigation).filter(Investigation.id == investigation_id).first()
            if not inv:
                return

            self._update_stage(db, inv, "ai_detection", "in_progress", 20)

            article_title: Optional[str] = None
            fetch_note: Optional[str] = None
            effective_text = (submitted_text or "").strip()

            if article_url and not effective_text:
                fetched_title, fetched_body, err = await self.claim_service.fetch_article_url(article_url)
                article_title = fetched_title
                if fetched_body:
                    effective_text = fetched_body
                else:
                    fetch_note = err or "Unable to extract text from article URL."
                    effective_text = f"Article URL submitted: {article_url}. {fetch_note}"
            elif article_url and effective_text:
                fetched_title, _, err = await self.claim_service.fetch_article_url(article_url)
                article_title = fetched_title
                if err:
                    fetch_note = err

            stages = dict(inv.stages_status or {})
            stages["claim_extraction"] = "in_progress"
            inv.stages_status = stages
            db.commit()

            ai_task = self.text_auth_service.analyze(effective_text, demo_mode=demo_mode)
            claim_task = self.claim_service.analyze_claims_and_sources(
                text=effective_text,
                article_url=article_url,
                context=inv.submitted_context,
                demo_mode=demo_mode,
            )
            ai_result, claim_bundle = await asyncio.gather(ai_task, claim_task)

            db.add(
                AIDetectionResult(
                    investigation_id=inv.id,
                    target_type="text",
                    provider=ai_result["provider"],
                    model_name=ai_result["model_name"],
                    status=ai_result["status"],
                    is_demo=ai_result["is_demo"],
                    detection_label=ai_result["detection_label"],
                    probability_score=ai_result.get("probability_score"),
                    confidence_level=ai_result["confidence_level"],
                    signals=ai_result.get("signals", []),
                    explanation=ai_result.get("explanation"),
                    limitations=ai_result.get("limitations"),
                )
            )

            limitations = list(claim_bundle.get("verification_limitations", []))
            if fetch_note:
                limitations.append(fetch_note)

            text_row = TextAnalysisResult(
                investigation_id=inv.id,
                submitted_text=effective_text,
                article_url=article_url,
                article_title=article_title,
                word_count=len(effective_text.split()),
                language="en",
                contextual_analysis=claim_bundle.get("contextual_analysis"),
                contradictions_found=claim_bundle.get("contradictions_found", []),
                verification_limitations=limitations,
                status=claim_bundle.get("status", "completed"),
                is_demo=claim_bundle.get("is_demo", False),
            )
            db.add(text_row)

            claim_models: List[ExtractedClaim] = []
            for c in claim_bundle.get("claims", []):
                cm = ExtractedClaim(
                    investigation_id=inv.id,
                    claim_text=c["claim_text"],
                    claim_type=c["claim_type"],
                    verification_status=c["verification_status"],
                    confidence_level=c["confidence_level"],
                    supporting_notes=c.get("supporting_notes"),
                    contradicting_notes=c.get("contradicting_notes"),
                    is_demo=c.get("is_demo", claim_bundle.get("is_demo", False)),
                )
                db.add(cm)
                claim_models.append(cm)
            db.flush()

            for s in claim_bundle.get("sources", []):
                c_idx = s.get("claim_index")
                claim_id = claim_models[c_idx].id if isinstance(c_idx, int) and 0 <= c_idx < len(claim_models) else None
                db.add(
                    EvidenceSource(
                        investigation_id=inv.id,
                        claim_id=claim_id,
                        title=s["title"][:500],
                        url=s["url"][:1024],
                        domain=s.get("domain"),
                        published_date=s.get("published_date"),
                        stance=s.get("stance", "neutral"),
                        reliability_note=s.get("reliability_note"),
                        snippet=s.get("snippet"),
                        is_demo=s.get("is_demo", False),
                    )
                )

            stages = dict(inv.stages_status or {})
            stages["ai_detection"] = "completed"
            stages["claim_extraction"] = "completed"
            stages["source_discovery"] = "completed"
            stages["contextual_analysis"] = "completed"
            stages["synthesis"] = "in_progress"
            inv.stages_status = stages
            inv.current_stage = "synthesis"
            inv.progress_percent = 82
            db.commit()

            synthesis = await self.synthesis_service.synthesize_text(
                text_analysis={
                    "word_count": text_row.word_count,
                    "article_url": article_url,
                    "contextual_analysis": text_row.contextual_analysis,
                    "contradictions_found": text_row.contradictions_found,
                    "verification_limitations": limitations,
                    "is_demo": text_row.is_demo,
                },
                ai_result=ai_result,
                claims=claim_bundle.get("claims", []),
                sources=claim_bundle.get("sources", []),
            )

            db.add(
                FinalReport(
                    investigation_id=inv.id,
                    verdict_category=synthesis["verdict_category"],
                    confidence_level=synthesis["confidence_level"],
                    evidence_confidence_score=synthesis.get("evidence_confidence_score"),
                    overall_assessment=synthesis["overall_assessment"],
                    supporting_evidence=synthesis["supporting_evidence"],
                    conflicting_evidence=synthesis["conflicting_evidence"],
                    missing_evidence=synthesis["missing_evidence"],
                    recommended_next_steps=synthesis["recommended_next_steps"],
                    limitations=synthesis["limitations"],
                    plain_english_summary=synthesis.get("plain_english_summary"),
                    synthesis_provider=synthesis["synthesis_provider"],
                    is_demo=synthesis["is_demo"],
                )
            )
            inv.is_demo_data = bool(synthesis["is_demo"])

            stages = dict(inv.stages_status or {})
            stages["synthesis"] = "completed"
            stages["report"] = "completed"
            inv.stages_status = stages
            inv.current_stage = "report"
            inv.progress_percent = 100
            inv.status = "completed"
            db.commit()
        except Exception as exc:
            inv = db.query(Investigation).filter(Investigation.id == investigation_id).first()
            if inv:
                inv.status = "failed"
                inv.error_message = str(exc)
                db.commit()
        finally:
            db.close()

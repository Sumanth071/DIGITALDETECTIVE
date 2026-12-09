import asyncio
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.models import (
    AIDetectionResult,
    EvidenceSource,
    ExtractedClaim,
    FinalReport,
    GeolocationResult,
    ImageMetadata,
    Investigation,
    ReverseSearchResult,
    TextAnalysisResult,
    UploadedMedia,
)
from app.services.claim_extraction import ClaimExtractionService
from app.services.evidence_synthesis import EvidenceSynthesisService
from app.services.geolocation_service import GeoLocationService
from app.services.image_authenticity import ImageAuthenticityService
from app.services.metadata_service import ImageMetadataService
from app.services.reverse_image_search import ReverseImageSearchService
from app.services.text_authenticity import TextAuthenticityService


IMAGE_STAGE_KEYS = [
    "upload",
    "metadata",
    "reverse_search",
    "geolocation",
    "ai_detection",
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
    keys = IMAGE_STAGE_KEYS if content_type == "image" else TEXT_STAGE_KEYS
    stages = {k: "pending" for k in keys}
    stages[keys[0]] = "completed"
    return stages


class OrchestrationEngine:
    """
    Central AI & OSINT Orchestration Engine.
    Coordinates independent analysis modules, runs parallel steps where appropriate,
    persists structured results across all relational tables, and generates the unified report.
    """

    def __init__(self) -> None:
        self.metadata_service = ImageMetadataService()
        self.reverse_search_service = ReverseImageSearchService()
        self.geolocation_service = GeoLocationService()
        self.image_auth_service = ImageAuthenticityService()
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

            # STEP 1: Metadata Analysis (real local EXIF/PNG/ELA)
            self._update_stage(db, inv, "metadata", "in_progress", 18)
            meta = self.metadata_service.analyze(media.file_path)
            media.width = meta.get("width")
            media.height = meta.get("height")

            img_meta = ImageMetadata(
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
            db.add(img_meta)
            self._update_stage(db, inv, "metadata", "completed", 32)

            # STEPS 2, 3, 4: Parallel execution of Reverse Search, Geolocation, and Image AI Detection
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

            reverse_results, geo_result, ai_result = await asyncio.gather(reverse_task, geo_task, ai_task)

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

            # Run AI text detection & Claim extraction + source discovery in parallel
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

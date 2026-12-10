from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import enforce_api_rate_limit, get_current_user
from app.api.routes_analyze import _serialize_investigation
from app.core.config import get_settings
from app.core.database import get_db
from app.models.models import AIDetectionResult, Investigation, UploadedMedia, User
from app.schemas.investigation import (
    DashboardStatsOut,
    InvestigationDetailOut,
    InvestigationSummaryOut,
)


router = APIRouter(
    prefix="/api",
    tags=["Investigations & Dashboard"],
    dependencies=[Depends(enforce_api_rate_limit)],
)


def _to_summary(inv: Investigation) -> InvestigationSummaryOut:
    return InvestigationSummaryOut(
        id=inv.id,
        title=inv.title,
        content_type=inv.content_type,
        status=inv.status,
        current_stage=inv.current_stage,
        progress_percent=inv.progress_percent,
        is_demo_data=inv.is_demo_data,
        verdict_category=inv.final_report.verdict_category if inv.final_report else None,
        confidence_level=inv.final_report.confidence_level if inv.final_report else None,
        created_at=inv.created_at,
        updated_at=inv.updated_at,
    )


@router.get("/investigations", response_model=List[InvestigationSummaryOut])
def list_investigations(
    search: Optional[str] = Query(default=None, max_length=200),
    content_type: Optional[str] = Query(default=None, pattern="^(image|video|audio|text)$"),
    verdict: Optional[str] = Query(default=None, max_length=60),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Investigation).filter(Investigation.user_id == current_user.id)
    if content_type:
        query = query.filter(Investigation.content_type == content_type)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(Investigation.title.ilike(term))

    items = query.order_by(Investigation.created_at.desc()).limit(limit).all()
    if verdict:
        items = [i for i in items if i.final_report and i.final_report.verdict_category == verdict]
    return [_to_summary(i) for i in items]


@router.get("/investigations/{investigation_id}", response_model=InvestigationDetailOut)
def get_investigation(
    investigation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = (
        db.query(Investigation)
        .filter(Investigation.id == investigation_id, Investigation.user_id == current_user.id)
        .first()
    )
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found.")
    return _serialize_investigation(inv)


@router.delete("/investigations/{investigation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_investigation(
    investigation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = (
        db.query(Investigation)
        .filter(Investigation.id == investigation_id, Investigation.user_id == current_user.id)
        .first()
    )
    if not inv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Investigation not found.")

    if inv.uploaded_media and inv.uploaded_media.file_path:
        try:
            Path(inv.uploaded_media.file_path).unlink(missing_ok=True)
        except Exception:
            pass

    db.delete(inv)
    db.commit()
    return None


@router.get("/dashboard/stats", response_model=DashboardStatsOut)
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    all_invs = (
        db.query(Investigation)
        .filter(Investigation.user_id == current_user.id)
        .order_by(Investigation.created_at.desc())
        .all()
    )

    total = len(all_invs)
    images_analyzed = sum(1 for i in all_invs if i.content_type == "image" and i.status == "completed")
    videos_analyzed = sum(1 for i in all_invs if i.content_type == "video" and i.status == "completed")
    audio_analyzed = sum(1 for i in all_invs if i.content_type == "audio" and i.status == "completed")
    text_completed = sum(1 for i in all_invs if i.content_type == "text" and i.status == "completed")

    potentially_ai = 0
    geolocated_count = 0
    confidence_scores: List[float] = []
    verdict_breakdown: dict[str, int] = {
        "Likely Authentic": 0,
        "Potentially Manipulated": 0,
        "Likely AI-Generated": 0,
        "Contextually Misleading": 0,
        "Inconclusive": 0,
    }
    modality_breakdown: dict[str, int] = {
        "Image": sum(1 for i in all_invs if i.content_type == "image"),
        "Video": sum(1 for i in all_invs if i.content_type == "video"),
        "Audio": sum(1 for i in all_invs if i.content_type == "audio"),
        "Text": sum(1 for i in all_invs if i.content_type == "text"),
    }

    for inv in all_invs:
        if inv.geolocation_result and inv.geolocation_result.coordinates_supported:
            geolocated_count += 1
        if inv.final_report:
            if inv.final_report.evidence_confidence_score is not None:
                confidence_scores.append(float(inv.final_report.evidence_confidence_score))
            v = inv.final_report.verdict_category
            verdict_breakdown[v] = verdict_breakdown.get(v, 0) + 1
            if v in ("Likely AI-Generated", "Potentially Manipulated"):
                potentially_ai += 1
                continue
        if any(a.detection_label == "likely_ai" for a in inv.ai_detection_results):
            potentially_ai += 1

    avg_conf = round(sum(confidence_scores) / len(confidence_scores), 1) if confidence_scores else None

    # Build 7-day activity series across all 4 modalities
    today = datetime.now(timezone.utc).date()
    day_buckets = {
        (today - timedelta(days=d)): {
            "date": (today - timedelta(days=d)).strftime("%b %d"),
            "images": 0,
            "videos": 0,
            "audio": 0,
            "text": 0,
            "total": 0,
        }
        for d in range(6, -1, -1)
    }
    for inv in all_invs:
        created_date = inv.created_at.date() if inv.created_at else today
        if created_date in day_buckets:
            day_buckets[created_date]["total"] += 1
            if inv.content_type == "image":
                day_buckets[created_date]["images"] += 1
            elif inv.content_type == "video":
                day_buckets[created_date]["videos"] += 1
            elif inv.content_type == "audio":
                day_buckets[created_date]["audio"] += 1
            else:
                day_buckets[created_date]["text"] += 1

    return DashboardStatsOut(
        total_investigations=total,
        images_analyzed=images_analyzed,
        videos_analyzed=videos_analyzed,
        audio_analyzed=audio_analyzed,
        text_analyses_completed=text_completed,
        potentially_ai_detected=potentially_ai,
        geolocated_count=geolocated_count,
        average_confidence_score=avg_conf,
        verdict_breakdown=verdict_breakdown,
        modality_breakdown=modality_breakdown,
        activity_series=list(day_buckets.values()),
        recent_investigations=[_to_summary(i) for i in all_invs[:8]],
        integrations=settings.integration_status(),
    )


@router.get("/media/{media_id}")
def get_protected_media(
    media_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    media = (
        db.query(UploadedMedia)
        .join(Investigation, UploadedMedia.investigation_id == Investigation.id)
        .filter(UploadedMedia.id == media_id, Investigation.user_id == current_user.id)
        .first()
    )
    if not media or not Path(media.file_path).exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Media file not found.")
    return FileResponse(media.file_path, media_type=media.mime_type)

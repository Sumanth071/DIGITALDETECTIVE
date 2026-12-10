from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import enforce_api_rate_limit, get_current_user
from app.core.database import get_db
from app.models.models import FinalReport, Investigation, User
from app.schemas.report import UnifiedReportOut
from app.services.pdf_report import generate_investigation_pdf


router = APIRouter(
    prefix="/api/reports",
    tags=["Reports"],
    dependencies=[Depends(enforce_api_rate_limit)],
)


def _find_investigation_for_report(
    report_or_inv_id: UUID,
    user_id: UUID,
    db: Session,
) -> Investigation:
    # Support lookup by either FinalReport.id or Investigation.id
    inv = (
        db.query(Investigation)
        .filter(Investigation.id == report_or_inv_id, Investigation.user_id == user_id)
        .first()
    )
    if not inv:
        report = db.query(FinalReport).filter(FinalReport.id == report_or_inv_id).first()
        if report:
            inv = (
                db.query(Investigation)
                .filter(Investigation.id == report.investigation_id, Investigation.user_id == user_id)
                .first()
            )
    if not inv or not inv.final_report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation report not found or still processing.",
        )
    return inv


@router.get("/{report_id}", response_model=UnifiedReportOut)
def get_report(
    report_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = _find_investigation_for_report(report_id, current_user.id, db)
    return UnifiedReportOut(
        report_id=inv.final_report.id,
        investigation_id=inv.id,
        title=inv.title,
        content_type=inv.content_type,
        status=inv.status,
        analysis_timestamp=inv.final_report.created_at,
        source_url=inv.source_url,
        submitted_context=inv.submitted_context,
        is_demo_data=inv.is_demo_data,
        uploaded_media=inv.uploaded_media,
        image_metadata=inv.image_metadata,
        reverse_search_results=inv.reverse_search_results,
        geolocation_result=inv.geolocation_result,
        ai_detection_results=inv.ai_detection_results,
        text_analysis_result=inv.text_analysis_result,
        extracted_claims=inv.extracted_claims,
        evidence_sources=inv.evidence_sources,
        media_forensics=inv.media_forensics,
        context_consistency=inv.context_consistency,
        final_report=inv.final_report,
    )


@router.get("/{report_id}/pdf")
def export_report_pdf(
    report_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    inv = _find_investigation_for_report(report_id, current_user.id, db)
    pdf_bytes = generate_investigation_pdf(inv)
    filename = f"geotraceai-report-{str(inv.id)[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

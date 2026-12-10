from datetime import datetime
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel

from app.schemas.investigation import (
    AIDetectionResultOut,
    ContextConsistencyResultOut,
    EvidenceSourceOut,
    ExtractedClaimOut,
    FinalReportOut,
    GeolocationResultOut,
    ImageMetadataOut,
    MediaForensicsResultOut,
    ReverseSearchResultOut,
    TextAnalysisResultOut,
    UploadedMediaOut,
)


class UnifiedReportOut(BaseModel):
    report_id: UUID
    investigation_id: UUID
    title: str
    content_type: str
    status: str
    analysis_timestamp: datetime
    source_url: Optional[str] = None
    submitted_context: Optional[str] = None
    is_demo_data: bool
    uploaded_media: Optional[UploadedMediaOut] = None
    image_metadata: Optional[ImageMetadataOut] = None
    reverse_search_results: List[ReverseSearchResultOut] = []
    geolocation_result: Optional[GeolocationResultOut] = None
    ai_detection_results: List[AIDetectionResultOut] = []
    text_analysis_result: Optional[TextAnalysisResultOut] = None
    extracted_claims: List[ExtractedClaimOut] = []
    evidence_sources: List[EvidenceSourceOut] = []
    media_forensics: Optional[MediaForensicsResultOut] = None
    context_consistency: Optional[ContextConsistencyResultOut] = None
    final_report: FinalReportOut

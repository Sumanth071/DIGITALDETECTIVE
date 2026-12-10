from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field, HttpUrl, field_validator


class TextAnalysisRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200)
    text: Optional[str] = Field(default=None, max_length=20000)
    article_url: Optional[str] = Field(default=None, max_length=1024)
    context: Optional[str] = Field(default=None, max_length=2000)
    use_demo_fallback: Optional[bool] = None

    @field_validator("article_url")
    @classmethod
    def validate_url(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v.strip():
            cleaned = v.strip()
            if not (cleaned.startswith("http://") or cleaned.startswith("https://")):
                raise ValueError("Article URL must start with http:// or https://")
            return cleaned
        return None


class UploadedMediaOut(BaseModel):
    id: UUID
    original_filename: str
    mime_type: str
    file_size_bytes: int
    sha256_hash: str
    width: Optional[int] = None
    height: Optional[int] = None

    model_config = {"from_attributes": True}


class ImageMetadataOut(BaseModel):
    exif_present: bool
    camera_make: Optional[str] = None
    camera_model: Optional[str] = None
    software_used: Optional[str] = None
    captured_at: Optional[str] = None
    gps_latitude: Optional[float] = None
    gps_longitude: Optional[float] = None
    gps_altitude: Optional[float] = None
    inconsistencies: List[str] = []
    raw_exif: Dict[str, Any] = {}
    forensic_notes: Optional[str] = None
    ela_score: Optional[float] = None

    model_config = {"from_attributes": True}


class ReverseSearchResultOut(BaseModel):
    id: UUID
    provider: str
    status: str
    is_demo: bool
    match_type: str
    source_url: Optional[str] = None
    page_title: Optional[str] = None
    domain: Optional[str] = None
    publication_date: Optional[str] = None
    similarity_score: Optional[float] = None
    context_mismatch: bool
    context_notes: Optional[str] = None
    thumbnail_url: Optional[str] = None

    model_config = {"from_attributes": True}


class GeolocationResultOut(BaseModel):
    provider: str
    status: str
    is_demo: bool
    possible_country: Optional[str] = None
    possible_region: Optional[str] = None
    possible_city: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    coordinates_supported: bool
    confidence_level: str
    confidence_score: Optional[float] = None
    visual_clues: List[str] = []
    alternative_possibilities: List[str] = []
    reasoning: Optional[str] = None
    limitations: Optional[str] = None

    model_config = {"from_attributes": True}


class AIDetectionResultOut(BaseModel):
    id: UUID
    target_type: str
    provider: str
    model_name: str
    status: str
    is_demo: bool
    detection_label: str
    probability_score: Optional[float] = None
    confidence_level: str
    signals: List[str] = []
    explanation: Optional[str] = None
    limitations: Optional[str] = None

    model_config = {"from_attributes": True}


class TextAnalysisResultOut(BaseModel):
    submitted_text: str
    article_url: Optional[str] = None
    article_title: Optional[str] = None
    word_count: int
    language: str
    contextual_analysis: Optional[str] = None
    contradictions_found: List[str] = []
    verification_limitations: List[str] = []
    status: str
    is_demo: bool

    model_config = {"from_attributes": True}


class ExtractedClaimOut(BaseModel):
    id: UUID
    claim_text: str
    claim_type: str
    verification_status: str
    confidence_level: str
    supporting_notes: Optional[str] = None
    contradicting_notes: Optional[str] = None
    is_demo: bool

    model_config = {"from_attributes": True}


class EvidenceSourceOut(BaseModel):
    id: UUID
    claim_id: Optional[UUID] = None
    title: str
    url: str
    domain: Optional[str] = None
    published_date: Optional[str] = None
    stance: str
    reliability_note: Optional[str] = None
    snippet: Optional[str] = None
    is_demo: bool

    model_config = {"from_attributes": True}


class MediaForensicsResultOut(BaseModel):
    media_kind: str
    container_format: str
    duration_seconds: Optional[float] = None
    codec: Optional[str] = None
    sample_rate: Optional[int] = None
    channels: Optional[int] = None
    bitrate_kbps: Optional[float] = None
    frame_rate: Optional[float] = None
    width: Optional[int] = None
    height: Optional[int] = None
    encoder_software: Optional[str] = None
    creation_time: Optional[str] = None
    gps_latitude: Optional[float] = None
    gps_longitude: Optional[float] = None
    acoustic_metrics: Dict[str, Any] = {}
    visual_temporal_metrics: Dict[str, Any] = {}
    transcript: Optional[str] = None
    anomalies: List[str] = []
    raw_metadata: Dict[str, Any] = {}
    forensic_summary: Optional[str] = None
    is_demo: bool = False

    model_config = {"from_attributes": True}


class ContextConsistencyResultOut(BaseModel):
    overall_status: str
    consistency_score: Optional[float] = None
    temporal_match: str = "unknown"
    geographic_match: str = "unknown"
    scene_match: str = "unknown"
    source_url_verified: bool = False
    mismatch_reasons: List[str] = []
    supporting_checks: List[str] = []
    plain_english_explanation: Optional[str] = None

    model_config = {"from_attributes": True}


class FinalReportOut(BaseModel):
    id: UUID
    investigation_id: UUID
    verdict_category: str
    confidence_level: str
    evidence_confidence_score: Optional[float] = None
    overall_assessment: str
    supporting_evidence: List[str] = []
    conflicting_evidence: List[str] = []
    missing_evidence: List[str] = []
    recommended_next_steps: List[str] = []
    limitations: List[str] = []
    plain_english_summary: Optional[Dict[str, Any]] = None
    synthesis_provider: str
    is_demo: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class InvestigationSummaryOut(BaseModel):
    id: UUID
    title: str
    content_type: str
    status: str
    current_stage: str
    progress_percent: int
    is_demo_data: bool
    verdict_category: Optional[str] = None
    confidence_level: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class InvestigationDetailOut(BaseModel):
    id: UUID
    title: str
    content_type: str
    status: str
    current_stage: str
    progress_percent: int
    stages_status: Dict[str, str] = {}
    source_url: Optional[str] = None
    submitted_context: Optional[str] = None
    is_demo_data: bool
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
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
    final_report: Optional[FinalReportOut] = None


class InvestigationCreatedOut(BaseModel):
    investigation_id: UUID
    status: str
    current_stage: str
    message: str


class DashboardStatsOut(BaseModel):
    total_investigations: int
    images_analyzed: int
    videos_analyzed: int = 0
    audio_analyzed: int = 0
    text_analyses_completed: int
    potentially_ai_detected: int
    geolocated_count: int = 0
    average_confidence_score: Optional[float] = None
    verdict_breakdown: Dict[str, int]
    modality_breakdown: Dict[str, int] = {}
    activity_series: List[Dict[str, Any]]
    recent_investigations: List[InvestigationSummaryOut]
    integrations: Dict[str, Dict[str, Any]]

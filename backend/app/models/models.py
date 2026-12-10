from datetime import datetime, timezone
import uuid

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base, GUID


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    organization = Column(String(150), nullable=True)
    role = Column(String(50), default="investigator", nullable=False)
    preferred_demo_mode = Column(Boolean, default=True, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    investigations = relationship(
        "Investigation",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class Investigation(Base, TimestampMixin):
    __tablename__ = "investigations"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    content_type = Column(String(20), nullable=False, index=True)  # "image" | "video" | "audio" | "text"
    status = Column(String(30), default="pending", nullable=False, index=True)
    current_stage = Column(String(80), default="queued", nullable=False)
    progress_percent = Column(Integer, default=0, nullable=False)
    stages_status = Column(JSON, default=dict, nullable=False)
    source_url = Column(String(1024), nullable=True)
    submitted_context = Column(Text, nullable=True)
    is_demo_data = Column(Boolean, default=False, nullable=False)
    error_message = Column(Text, nullable=True)

    user = relationship("User", back_populates="investigations")
    uploaded_media = relationship(
        "UploadedMedia",
        back_populates="investigation",
        uselist=False,
        cascade="all, delete-orphan",
    )
    image_metadata = relationship(
        "ImageMetadata",
        back_populates="investigation",
        uselist=False,
        cascade="all, delete-orphan",
    )
    reverse_search_results = relationship(
        "ReverseSearchResult",
        back_populates="investigation",
        cascade="all, delete-orphan",
    )
    geolocation_result = relationship(
        "GeolocationResult",
        back_populates="investigation",
        uselist=False,
        cascade="all, delete-orphan",
    )
    ai_detection_results = relationship(
        "AIDetectionResult",
        back_populates="investigation",
        cascade="all, delete-orphan",
    )
    text_analysis_result = relationship(
        "TextAnalysisResult",
        back_populates="investigation",
        uselist=False,
        cascade="all, delete-orphan",
    )
    extracted_claims = relationship(
        "ExtractedClaim",
        back_populates="investigation",
        cascade="all, delete-orphan",
    )
    evidence_sources = relationship(
        "EvidenceSource",
        back_populates="investigation",
        cascade="all, delete-orphan",
    )
    media_forensics = relationship(
        "MediaForensicsResult",
        back_populates="investigation",
        uselist=False,
        cascade="all, delete-orphan",
    )
    context_consistency = relationship(
        "ContextConsistencyResult",
        back_populates="investigation",
        uselist=False,
        cascade="all, delete-orphan",
    )
    final_report = relationship(
        "FinalReport",
        back_populates="investigation",
        uselist=False,
        cascade="all, delete-orphan",
    )


class UploadedMedia(Base, TimestampMixin):
    __tablename__ = "uploaded_media"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(
        GUID(),
        ForeignKey("investigations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    mime_type = Column(String(100), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    sha256_hash = Column(String(64), nullable=False)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)

    investigation = relationship("Investigation", back_populates="uploaded_media")


class ImageMetadata(Base, TimestampMixin):
    __tablename__ = "image_metadata"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(
        GUID(),
        ForeignKey("investigations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    exif_present = Column(Boolean, default=False, nullable=False)
    camera_make = Column(String(120), nullable=True)
    camera_model = Column(String(120), nullable=True)
    software_used = Column(String(200), nullable=True)
    captured_at = Column(String(100), nullable=True)
    gps_latitude = Column(Float, nullable=True)
    gps_longitude = Column(Float, nullable=True)
    gps_altitude = Column(Float, nullable=True)
    inconsistencies = Column(JSON, default=list, nullable=False)
    raw_exif = Column(JSON, default=dict, nullable=False)
    forensic_notes = Column(Text, nullable=True)
    ela_score = Column(Float, nullable=True)

    investigation = relationship("Investigation", back_populates="image_metadata")


class ReverseSearchResult(Base, TimestampMixin):
    __tablename__ = "reverse_search_results"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(
        GUID(),
        ForeignKey("investigations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider = Column(String(100), nullable=False)
    status = Column(String(40), nullable=False)  # completed | unavailable | error
    is_demo = Column(Boolean, default=False, nullable=False)
    match_type = Column(String(40), nullable=False)  # exact | visually_similar | none | unavailable
    source_url = Column(String(1024), nullable=True)
    page_title = Column(String(500), nullable=True)
    domain = Column(String(255), nullable=True)
    publication_date = Column(String(100), nullable=True)
    similarity_score = Column(Float, nullable=True)
    context_mismatch = Column(Boolean, default=False, nullable=False)
    context_notes = Column(Text, nullable=True)
    thumbnail_url = Column(String(1024), nullable=True)
    raw_payload = Column(JSON, default=dict, nullable=False)

    investigation = relationship("Investigation", back_populates="reverse_search_results")


class GeolocationResult(Base, TimestampMixin):
    __tablename__ = "geolocation_results"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(
        GUID(),
        ForeignKey("investigations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    provider = Column(String(100), nullable=False)
    status = Column(String(40), nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False)
    possible_country = Column(String(150), nullable=True)
    possible_region = Column(String(150), nullable=True)
    possible_city = Column(String(150), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    coordinates_supported = Column(Boolean, default=False, nullable=False)
    confidence_level = Column(String(40), nullable=False)
    confidence_score = Column(Float, nullable=True)
    visual_clues = Column(JSON, default=list, nullable=False)
    alternative_possibilities = Column(JSON, default=list, nullable=False)
    reasoning = Column(Text, nullable=True)
    limitations = Column(Text, nullable=True)

    investigation = relationship("Investigation", back_populates="geolocation_result")


class AIDetectionResult(Base, TimestampMixin):
    __tablename__ = "ai_detection_results"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(
        GUID(),
        ForeignKey("investigations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    target_type = Column(String(20), nullable=False)  # image | video | audio | text
    provider = Column(String(100), nullable=False)
    model_name = Column(String(120), nullable=False)
    status = Column(String(40), nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False)
    detection_label = Column(String(60), nullable=False)
    probability_score = Column(Float, nullable=True)
    confidence_level = Column(String(40), nullable=False)
    signals = Column(JSON, default=list, nullable=False)
    explanation = Column(Text, nullable=True)
    limitations = Column(Text, nullable=True)

    investigation = relationship("Investigation", back_populates="ai_detection_results")


class TextAnalysisResult(Base, TimestampMixin):
    __tablename__ = "text_analysis_results"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(
        GUID(),
        ForeignKey("investigations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    submitted_text = Column(Text, nullable=False)
    article_url = Column(String(1024), nullable=True)
    article_title = Column(String(500), nullable=True)
    word_count = Column(Integer, default=0, nullable=False)
    language = Column(String(40), default="en", nullable=False)
    contextual_analysis = Column(Text, nullable=True)
    contradictions_found = Column(JSON, default=list, nullable=False)
    verification_limitations = Column(JSON, default=list, nullable=False)
    status = Column(String(40), nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False)

    investigation = relationship("Investigation", back_populates="text_analysis_result")


class ExtractedClaim(Base, TimestampMixin):
    __tablename__ = "extracted_claims"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(
        GUID(),
        ForeignKey("investigations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    claim_text = Column(Text, nullable=False)
    claim_type = Column(String(80), nullable=False)
    verification_status = Column(String(40), nullable=False)
    confidence_level = Column(String(40), nullable=False)
    supporting_notes = Column(Text, nullable=True)
    contradicting_notes = Column(Text, nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False)

    investigation = relationship("Investigation", back_populates="extracted_claims")
    sources = relationship("EvidenceSource", back_populates="claim")


class EvidenceSource(Base, TimestampMixin):
    __tablename__ = "evidence_sources"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(
        GUID(),
        ForeignKey("investigations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    claim_id = Column(GUID(), ForeignKey("extracted_claims.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(500), nullable=False)
    url = Column(String(1024), nullable=False)
    domain = Column(String(255), nullable=True)
    published_date = Column(String(100), nullable=True)
    stance = Column(String(40), nullable=False)  # supporting | contradicting | contextual | neutral
    reliability_note = Column(Text, nullable=True)
    snippet = Column(Text, nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False)

    investigation = relationship("Investigation", back_populates="evidence_sources")
    claim = relationship("ExtractedClaim", back_populates="sources")


class FinalReport(Base, TimestampMixin):
    __tablename__ = "final_reports"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(
        GUID(),
        ForeignKey("investigations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    verdict_category = Column(String(60), nullable=False)
    confidence_level = Column(String(40), nullable=False)
    evidence_confidence_score = Column(Float, nullable=True)
    overall_assessment = Column(Text, nullable=False)
    supporting_evidence = Column(JSON, default=list, nullable=False)
    conflicting_evidence = Column(JSON, default=list, nullable=False)
    missing_evidence = Column(JSON, default=list, nullable=False)
    recommended_next_steps = Column(JSON, default=list, nullable=False)
    limitations = Column(JSON, default=list, nullable=False)
    plain_english_summary = Column(JSON, default=dict, nullable=True)
    synthesis_provider = Column(String(100), nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False)

    investigation = relationship("Investigation", back_populates="final_report")


class MediaForensicsResult(Base, TimestampMixin):
    __tablename__ = "media_forensics_results"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(
        GUID(),
        ForeignKey("investigations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    media_kind = Column(String(20), nullable=False)  # video | audio
    container_format = Column(String(40), nullable=False)
    duration_seconds = Column(Float, nullable=True)
    codec = Column(String(120), nullable=True)
    sample_rate = Column(Integer, nullable=True)
    channels = Column(Integer, nullable=True)
    bitrate_kbps = Column(Float, nullable=True)
    frame_rate = Column(Float, nullable=True)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    encoder_software = Column(String(200), nullable=True)
    creation_time = Column(String(100), nullable=True)
    gps_latitude = Column(Float, nullable=True)
    gps_longitude = Column(Float, nullable=True)
    acoustic_metrics = Column(JSON, default=dict, nullable=False)
    visual_temporal_metrics = Column(JSON, default=dict, nullable=False)
    transcript = Column(Text, nullable=True)
    anomalies = Column(JSON, default=list, nullable=False)
    raw_metadata = Column(JSON, default=dict, nullable=False)
    forensic_summary = Column(Text, nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False)

    investigation = relationship("Investigation", back_populates="media_forensics")


class ContextConsistencyResult(Base, TimestampMixin):
    __tablename__ = "context_consistency_results"

    id = Column(GUID(), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(
        GUID(),
        ForeignKey("investigations.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    overall_status = Column(String(40), nullable=False)  # consistent | mismatch_detected | inconclusive | not_applicable
    consistency_score = Column(Float, nullable=True)
    temporal_match = Column(String(40), nullable=False, default="unknown")
    geographic_match = Column(String(40), nullable=False, default="unknown")
    scene_match = Column(String(40), nullable=False, default="unknown")
    source_url_verified = Column(Boolean, default=False, nullable=False)
    mismatch_reasons = Column(JSON, default=list, nullable=False)
    supporting_checks = Column(JSON, default=list, nullable=False)
    plain_english_explanation = Column(Text, nullable=True)

    investigation = relationship("Investigation", back_populates="context_consistency")

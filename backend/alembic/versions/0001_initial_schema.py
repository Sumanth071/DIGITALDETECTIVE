"""Initial schema for Digital Detective (11 core tables).

Revision ID: 0001_initial_schema
Revises: 
Create Date: 2026-12-07

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from app.core.database import GUID

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("organization", sa.String(length=150), nullable=True),
        sa.Column("role", sa.String(length=50), nullable=False),
        sa.Column("preferred_demo_mode", sa.Boolean(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    op.create_table(
        "investigations",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("user_id", GUID(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("current_stage", sa.String(length=80), nullable=False),
        sa.Column("progress_percent", sa.Integer(), nullable=False),
        sa.Column("stages_status", sa.JSON(), nullable=False),
        sa.Column("source_url", sa.String(length=1024), nullable=True),
        sa.Column("submitted_context", sa.Text(), nullable=True),
        sa.Column("is_demo_data", sa.Boolean(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_investigations_content_type"), "investigations", ["content_type"], unique=False)
    op.create_index(op.f("ix_investigations_status"), "investigations", ["status"], unique=False)
    op.create_index(op.f("ix_investigations_user_id"), "investigations", ["user_id"], unique=False)

    op.create_table(
        "uploaded_media",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("investigation_id", GUID(), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("stored_filename", sa.String(length=255), nullable=False),
        sa.Column("file_path", sa.String(length=512), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256_hash", sa.String(length=64), nullable=False),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("investigation_id"),
    )

    op.create_table(
        "image_metadata",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("investigation_id", GUID(), nullable=False),
        sa.Column("exif_present", sa.Boolean(), nullable=False),
        sa.Column("camera_make", sa.String(length=120), nullable=True),
        sa.Column("camera_model", sa.String(length=120), nullable=True),
        sa.Column("software_used", sa.String(length=200), nullable=True),
        sa.Column("captured_at", sa.String(length=100), nullable=True),
        sa.Column("gps_latitude", sa.Float(), nullable=True),
        sa.Column("gps_longitude", sa.Float(), nullable=True),
        sa.Column("gps_altitude", sa.Float(), nullable=True),
        sa.Column("inconsistencies", sa.JSON(), nullable=False),
        sa.Column("raw_exif", sa.JSON(), nullable=False),
        sa.Column("forensic_notes", sa.Text(), nullable=True),
        sa.Column("ela_score", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("investigation_id"),
    )

    op.create_table(
        "reverse_search_results",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("investigation_id", GUID(), nullable=False),
        sa.Column("provider", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("match_type", sa.String(length=40), nullable=False),
        sa.Column("source_url", sa.String(length=1024), nullable=True),
        sa.Column("page_title", sa.String(length=500), nullable=True),
        sa.Column("domain", sa.String(length=255), nullable=True),
        sa.Column("publication_date", sa.String(length=100), nullable=True),
        sa.Column("similarity_score", sa.Float(), nullable=True),
        sa.Column("context_mismatch", sa.Boolean(), nullable=False),
        sa.Column("context_notes", sa.Text(), nullable=True),
        sa.Column("thumbnail_url", sa.String(length=1024), nullable=True),
        sa.Column("raw_payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_reverse_search_results_investigation_id"), "reverse_search_results", ["investigation_id"], unique=False)

    op.create_table(
        "geolocation_results",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("investigation_id", GUID(), nullable=False),
        sa.Column("provider", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("possible_country", sa.String(length=150), nullable=True),
        sa.Column("possible_region", sa.String(length=150), nullable=True),
        sa.Column("possible_city", sa.String(length=150), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("coordinates_supported", sa.Boolean(), nullable=False),
        sa.Column("confidence_level", sa.String(length=40), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=True),
        sa.Column("visual_clues", sa.JSON(), nullable=False),
        sa.Column("alternative_possibilities", sa.JSON(), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=True),
        sa.Column("limitations", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("investigation_id"),
    )

    op.create_table(
        "ai_detection_results",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("investigation_id", GUID(), nullable=False),
        sa.Column("target_type", sa.String(length=20), nullable=False),
        sa.Column("provider", sa.String(length=100), nullable=False),
        sa.Column("model_name", sa.String(length=120), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("detection_label", sa.String(length=60), nullable=False),
        sa.Column("probability_score", sa.Float(), nullable=True),
        sa.Column("confidence_level", sa.String(length=40), nullable=False),
        sa.Column("signals", sa.JSON(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("limitations", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_ai_detection_results_investigation_id"), "ai_detection_results", ["investigation_id"], unique=False)

    op.create_table(
        "text_analysis_results",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("investigation_id", GUID(), nullable=False),
        sa.Column("submitted_text", sa.Text(), nullable=False),
        sa.Column("article_url", sa.String(length=1024), nullable=True),
        sa.Column("article_title", sa.String(length=500), nullable=True),
        sa.Column("word_count", sa.Integer(), nullable=False),
        sa.Column("language", sa.String(length=40), nullable=False),
        sa.Column("contextual_analysis", sa.Text(), nullable=True),
        sa.Column("contradictions_found", sa.JSON(), nullable=False),
        sa.Column("verification_limitations", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("investigation_id"),
    )

    op.create_table(
        "extracted_claims",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("investigation_id", GUID(), nullable=False),
        sa.Column("claim_text", sa.Text(), nullable=False),
        sa.Column("claim_type", sa.String(length=80), nullable=False),
        sa.Column("verification_status", sa.String(length=40), nullable=False),
        sa.Column("confidence_level", sa.String(length=40), nullable=False),
        sa.Column("supporting_notes", sa.Text(), nullable=True),
        sa.Column("contradicting_notes", sa.Text(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_extracted_claims_investigation_id"), "extracted_claims", ["investigation_id"], unique=False)

    op.create_table(
        "evidence_sources",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("investigation_id", GUID(), nullable=False),
        sa.Column("claim_id", GUID(), nullable=True),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("url", sa.String(length=1024), nullable=False),
        sa.Column("domain", sa.String(length=255), nullable=True),
        sa.Column("published_date", sa.String(length=100), nullable=True),
        sa.Column("stance", sa.String(length=40), nullable=False),
        sa.Column("reliability_note", sa.Text(), nullable=True),
        sa.Column("snippet", sa.Text(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["claim_id"], ["extracted_claims.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_evidence_sources_investigation_id"), "evidence_sources", ["investigation_id"], unique=False)

    op.create_table(
        "final_reports",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("investigation_id", GUID(), nullable=False),
        sa.Column("verdict_category", sa.String(length=60), nullable=False),
        sa.Column("confidence_level", sa.String(length=40), nullable=False),
        sa.Column("evidence_confidence_score", sa.Float(), nullable=True),
        sa.Column("overall_assessment", sa.Text(), nullable=False),
        sa.Column("supporting_evidence", sa.JSON(), nullable=False),
        sa.Column("conflicting_evidence", sa.JSON(), nullable=False),
        sa.Column("missing_evidence", sa.JSON(), nullable=False),
        sa.Column("recommended_next_steps", sa.JSON(), nullable=False),
        sa.Column("limitations", sa.JSON(), nullable=False),
        sa.Column("synthesis_provider", sa.String(length=100), nullable=False),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("investigation_id"),
    )


def downgrade() -> None:
    op.drop_table("final_reports")
    op.drop_index(op.f("ix_evidence_sources_investigation_id"), table_name="evidence_sources")
    op.drop_table("evidence_sources")
    op.drop_index(op.f("ix_extracted_claims_investigation_id"), table_name="extracted_claims")
    op.drop_table("extracted_claims")
    op.drop_table("text_analysis_results")
    op.drop_index(op.f("ix_ai_detection_results_investigation_id"), table_name="ai_detection_results")
    op.drop_table("ai_detection_results")
    op.drop_table("geolocation_results")
    op.drop_index(op.f("ix_reverse_search_results_investigation_id"), table_name="reverse_search_results")
    op.drop_table("reverse_search_results")
    op.drop_table("image_metadata")
    op.drop_table("uploaded_media")
    op.drop_index(op.f("ix_investigations_user_id"), table_name="investigations")
    op.drop_index(op.f("ix_investigations_status"), table_name="investigations")
    op.drop_index(op.f("ix_investigations_content_type"), table_name="investigations")
    op.drop_table("investigations")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")

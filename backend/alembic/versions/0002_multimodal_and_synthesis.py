"""Add multimodal video/audio forensics, context consistency, and plain-English report summary.

Revision ID: 0002_multimodal_and_synthesis
Revises: 0001_initial_schema
Create Date: 2026-12-10

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from app.core.database import GUID

revision: str = "0002_multimodal_and_synthesis"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("final_reports", sa.Column("plain_english_summary", sa.JSON(), nullable=True))

    op.create_table(
        "media_forensics_results",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("investigation_id", GUID(), nullable=False),
        sa.Column("media_kind", sa.String(length=20), nullable=False),
        sa.Column("container_format", sa.String(length=40), nullable=False),
        sa.Column("duration_seconds", sa.Float(), nullable=True),
        sa.Column("codec", sa.String(length=120), nullable=True),
        sa.Column("sample_rate", sa.Integer(), nullable=True),
        sa.Column("channels", sa.Integer(), nullable=True),
        sa.Column("bitrate_kbps", sa.Float(), nullable=True),
        sa.Column("frame_rate", sa.Float(), nullable=True),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("encoder_software", sa.String(length=200), nullable=True),
        sa.Column("creation_time", sa.String(length=100), nullable=True),
        sa.Column("gps_latitude", sa.Float(), nullable=True),
        sa.Column("gps_longitude", sa.Float(), nullable=True),
        sa.Column("acoustic_metrics", sa.JSON(), nullable=False),
        sa.Column("visual_temporal_metrics", sa.JSON(), nullable=False),
        sa.Column("transcript", sa.Text(), nullable=True),
        sa.Column("anomalies", sa.JSON(), nullable=False),
        sa.Column("raw_metadata", sa.JSON(), nullable=False),
        sa.Column("forensic_summary", sa.Text(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("investigation_id"),
    )

    op.create_table(
        "context_consistency_results",
        sa.Column("id", GUID(), nullable=False),
        sa.Column("investigation_id", GUID(), nullable=False),
        sa.Column("overall_status", sa.String(length=40), nullable=False),
        sa.Column("consistency_score", sa.Float(), nullable=True),
        sa.Column("temporal_match", sa.String(length=40), nullable=False),
        sa.Column("geographic_match", sa.String(length=40), nullable=False),
        sa.Column("scene_match", sa.String(length=40), nullable=False),
        sa.Column("source_url_verified", sa.Boolean(), nullable=False),
        sa.Column("mismatch_reasons", sa.JSON(), nullable=False),
        sa.Column("supporting_checks", sa.JSON(), nullable=False),
        sa.Column("plain_english_explanation", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["investigation_id"], ["investigations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("investigation_id"),
    )


def downgrade() -> None:
    op.drop_table("context_consistency_results")
    op.drop_table("media_forensics_results")
    op.drop_column("final_reports", "plain_english_summary")

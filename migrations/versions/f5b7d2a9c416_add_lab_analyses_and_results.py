"""add lab analyses and results

Revision ID: f5b7d2a9c416
Revises: e3a8c1f2d604
Create Date: 2026-11-27

"""
from alembic import op
import sqlalchemy as sa


revision = "f5b7d2a9c416"
down_revision = "e3a8c1f2d604"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "lab_analyses",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("report_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("summary", sa.String(length=1000), nullable=False),
        sa.Column("uncertainty", sa.String(length=500), nullable=False),
        sa.Column("safety_guidance", sa.String(length=500), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["report_id"], ["health_reports.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("report_id"),
    )
    op.create_table(
        "lab_results",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("analysis_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("value", sa.String(length=100), nullable=False),
        sa.Column("unit", sa.String(length=50), nullable=True),
        sa.Column("reference_range", sa.String(length=150), nullable=True),
        sa.Column("uncertainty", sa.String(length=300), nullable=True),
        sa.ForeignKeyConstraint(["analysis_id"], ["lab_analyses.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade():
    op.drop_table("lab_results")
    op.drop_table("lab_analyses")

"""add prescription digitization and electronic prescriptions

Revision ID: c82f7b19d4a6
Revises: a7c9e1b4d582
Create Date: 2026-12-03

"""
from alembic import op
import sqlalchemy as sa


revision = "c82f7b19d4a6"
down_revision = "a7c9e1b4d582"
branch_labels = None
depends_on = None


def upgrade():
    op.create_unique_constraint(
        "uq_prescription_records_source_report",
        "prescription_records",
        ["source_report_id"],
    )
    op.create_table(
        "prescription_draft_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("prescription_record_id", sa.Integer(), nullable=False),
        sa.Column("medicine", sa.String(length=150), nullable=False),
        sa.Column("dose", sa.String(length=100), nullable=False),
        sa.Column("frequency", sa.String(length=100), nullable=False),
        sa.ForeignKeyConstraint(
            ["prescription_record_id"],
            ["prescription_records.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "electronic_prescriptions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("appointment_id", sa.Integer(), nullable=False),
        sa.Column("doctor_id", sa.Integer(), nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("source_record_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("issued_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["appointment_id"], ["appointments.id"]),
        sa.ForeignKeyConstraint(["doctor_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["patient_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["source_record_id"], ["prescription_records.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "electronic_prescription_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("electronic_prescription_id", sa.Integer(), nullable=False),
        sa.Column("medicine", sa.String(length=150), nullable=False),
        sa.Column("dose", sa.String(length=100), nullable=False),
        sa.Column("frequency", sa.String(length=100), nullable=False),
        sa.ForeignKeyConstraint(
            ["electronic_prescription_id"],
            ["electronic_prescriptions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade():
    op.drop_table("electronic_prescription_items")
    op.drop_table("electronic_prescriptions")
    op.drop_table("prescription_draft_items")
    op.drop_constraint(
        "uq_prescription_records_source_report",
        "prescription_records",
        type_="unique",
    )

"""add doctor verification audit fields

Revision ID: d41a92f5bc63
Revises: c82f7b19d4a6
Create Date: 2026-12-03

"""
from alembic import op
import sqlalchemy as sa


revision = "d41a92f5bc63"
down_revision = "c82f7b19d4a6"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "users",
        sa.Column(
            "is_verified",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.alter_column(
        "users",
        "is_verified",
        existing_type=sa.Boolean(),
        server_default=None,
    )
    op.add_column(
        "users",
        sa.Column("verified_at", sa.DateTime(), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("verified_by_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_users_verified_by_id_users",
        "users",
        "users",
        ["verified_by_id"],
        ["id"],
    )


def downgrade():
    op.drop_constraint(
        "fk_users_verified_by_id_users",
        "users",
        type_="foreignkey",
    )
    op.drop_column("users", "verified_by_id")
    op.drop_column("users", "verified_at")
    op.drop_column("users", "is_verified")

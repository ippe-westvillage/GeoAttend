"""add course multi-period and auto-schedule fields

Revision ID: 0003_course_multi_period_auto
Revises: 0002_building_coord_ovr
Create Date: 2026-04-10 00:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0003_course_multi_period_auto"
down_revision: str | None = "0002_building_coord_ovr"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "courses",
        sa.Column("period_count", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column(
        "courses",
        sa.Column("is_auto_schedule_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )

    op.alter_column("courses", "period_count", server_default=None)
    op.alter_column("courses", "is_auto_schedule_enabled", server_default=None)


def downgrade() -> None:
    op.drop_column("courses", "is_auto_schedule_enabled")
    op.drop_column("courses", "period_count")

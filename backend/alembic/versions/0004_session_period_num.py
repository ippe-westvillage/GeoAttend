"""add period_number to course sessions

Revision ID: 0004_session_period_num
Revises: 0003_course_multi_period_auto
Create Date: 2026-04-10 15:20:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0004_session_period_num"
down_revision: str | None = "0003_course_multi_period_auto"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("course_sessions", sa.Column("period_number", sa.Integer(), nullable=True))
    op.create_index(
        "ix_course_sessions_period_number",
        "course_sessions",
        ["period_number"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_course_sessions_period_number", table_name="course_sessions")
    op.drop_column("course_sessions", "period_number")

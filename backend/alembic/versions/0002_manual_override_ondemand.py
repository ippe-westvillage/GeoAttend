"""add manual override ondemand attendance status

Revision ID: 0002_manual_override_ondemand
Revises: 0001_initial
Create Date: 2026-04-23 00:00:00
"""

from collections.abc import Sequence

from alembic import op


revision: str = "0002_manual_override_ondemand"
down_revision: str | None = "0004_session_period_num"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TYPE attendancestatus ADD VALUE IF NOT EXISTS 'MANUAL_OVERRIDE_ONDEMAND'")


def downgrade() -> None:
    # PostgreSQL enum values are not removed here to avoid destructive data migration.
    pass

"""align postgres enum labels with SQLAlchemy enum names

Revision ID: 0005_enum_name_alignment
Revises: 0002_manual_override_ondemand
Create Date: 2026-04-23 00:10:00
"""

from collections.abc import Sequence

from alembic import op


revision: str = "0005_enum_name_alignment"
down_revision: str | None = "0002_manual_override_ondemand"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    statements = (
        "ALTER TYPE semesterenum ADD VALUE IF NOT EXISTS 'SPRING'",
        "ALTER TYPE semesterenum ADD VALUE IF NOT EXISTS 'FALL'",
        "ALTER TYPE locationsourcestatus ADD VALUE IF NOT EXISTS 'SUCCESS'",
        "ALTER TYPE locationsourcestatus ADD VALUE IF NOT EXISTS 'GPS_FAILED'",
        "ALTER TYPE locationsourcestatus ADD VALUE IF NOT EXISTS 'AUTH_FAILED'",
        "ALTER TYPE locationsourcestatus ADD VALUE IF NOT EXISTS 'SESSION_EXPIRED'",
        "ALTER TYPE locationsourcestatus ADD VALUE IF NOT EXISTS 'DEVICE_NOT_FOUND'",
        "ALTER TYPE locationsourcestatus ADD VALUE IF NOT EXISTS 'PAYLOAD_MISSING'",
        "ALTER TYPE pointstatus ADD VALUE IF NOT EXISTS 'WITHIN_RADIUS'",
        "ALTER TYPE pointstatus ADD VALUE IF NOT EXISTS 'OUTSIDE_RADIUS'",
        "ALTER TYPE pointstatus ADD VALUE IF NOT EXISTS 'GPS_FAILED'",
        "ALTER TYPE pointstatus ADD VALUE IF NOT EXISTS 'NOT_APPLICABLE'",
        "ALTER TYPE attendancestatus ADD VALUE IF NOT EXISTS 'PRESENT'",
        "ALTER TYPE attendancestatus ADD VALUE IF NOT EXISTS 'ABSENT'",
        "ALTER TYPE attendancestatus ADD VALUE IF NOT EXISTS 'ONDEMAND'",
        "ALTER TYPE attendancestatus ADD VALUE IF NOT EXISTS 'ALL_ONDEMAND'",
        "ALTER TYPE attendancestatus ADD VALUE IF NOT EXISTS 'GPS_FAILED'",
        "ALTER TYPE attendancestatus ADD VALUE IF NOT EXISTS 'MANUAL_OVERRIDE_PRESENT'",
        "ALTER TYPE attendancestatus ADD VALUE IF NOT EXISTS 'MANUAL_OVERRIDE_ABSENT'",
        "ALTER TYPE attendancestatus ADD VALUE IF NOT EXISTS 'MANUAL_OVERRIDE_ONDEMAND'",
        "ALTER TYPE attendancestatus ADD VALUE IF NOT EXISTS 'NOT_APPLICABLE'",
        "ALTER TYPE attendancestatus ADD VALUE IF NOT EXISTS 'NEEDS_REVIEW'",
    )
    for statement in statements:
        op.execute(statement)


def downgrade() -> None:
    # Enum value removal is intentionally omitted because it is destructive in PostgreSQL.
    pass

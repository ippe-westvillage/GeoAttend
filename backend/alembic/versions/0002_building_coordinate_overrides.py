"""add building coordinate override table

Revision ID: 0002_building_coord_ovr
Revises: 0001_initial
Create Date: 2026-04-02 00:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0002_building_coord_ovr"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "building_coordinate_overrides",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("building_name", sa.String(length=120), nullable=False),
        sa.Column("latitude", sa.Numeric(10, 7), nullable=False),
        sa.Column("longitude", sa.Numeric(10, 7), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("building_name"),
    )
    op.create_index(
        op.f("ix_building_coordinate_overrides_id"),
        "building_coordinate_overrides",
        ["id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_building_coordinate_overrides_building_name"),
        "building_coordinate_overrides",
        ["building_name"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_building_coordinate_overrides_building_name"), table_name="building_coordinate_overrides")
    op.drop_index(op.f("ix_building_coordinate_overrides_id"), table_name="building_coordinate_overrides")
    op.drop_table("building_coordinate_overrides")

"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-04-01 12:00:00
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


attendance_status = postgresql.ENUM(
    "present",
    "absent",
    "ondemand",
    "all_ondemand",
    "gps_failed",
    "manual_override_present",
    "manual_override_absent",
    "not_applicable",
    "needs_review",
    name="attendancestatus",
    create_type=False,
)

location_source_status = postgresql.ENUM(
    "success",
    "gps_failed",
    "auth_failed",
    "session_expired",
    "device_not_found",
    "payload_missing",
    name="locationsourcestatus",
    create_type=False,
)

point_status = postgresql.ENUM(
    "within_radius",
    "outside_radius",
    "gps_failed",
    "not_applicable",
    name="pointstatus",
    create_type=False,
)

semester_enum = postgresql.ENUM("spring", "fall", name="semesterenum", create_type=False)


def upgrade() -> None:
    bind = op.get_bind()
    attendance_status.create(bind, checkfirst=True)
    location_source_status.create(bind, checkfirst=True)
    point_status.create(bind, checkfirst=True)
    semester_enum.create(bind, checkfirst=True)

    op.create_table(
        "devices",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("apple_device_id", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("apple_device_id"),
    )
    op.create_index(op.f("ix_devices_id"), "devices", ["id"], unique=False)

    op.create_table(
        "classrooms",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("building_name", sa.String(length=120), nullable=False),
        sa.Column("room_name", sa.String(length=120), nullable=False),
        sa.Column("latitude", sa.Numeric(10, 7), nullable=False),
        sa.Column("longitude", sa.Numeric(10, 7), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_classrooms_id"), "classrooms", ["id"], unique=False)
    op.create_index(op.f("ix_classrooms_building_name"), "classrooms", ["building_name"], unique=False)
    op.create_index(op.f("ix_classrooms_room_name"), "classrooms", ["room_name"], unique=False)

    op.create_table(
        "period_definitions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("period_number", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("period_number"),
    )
    op.create_index(op.f("ix_period_definitions_id"), "period_definitions", ["id"], unique=False)
    op.create_index(
        op.f("ix_period_definitions_period_number"),
        "period_definitions",
        ["period_number"],
        unique=False,
    )

    op.create_table(
        "courses",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("course_name", sa.String(length=255), nullable=False),
        sa.Column("semester", semester_enum, nullable=False),
        sa.Column("weekday", sa.Integer(), nullable=False),
        sa.Column("period", sa.Integer(), nullable=False),
        sa.Column("classroom_id", sa.Integer(), nullable=True),
        sa.Column("is_all_ondemand", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("total_sessions", sa.Integer(), nullable=False, server_default="15"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["classroom_id"], ["classrooms.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("semester", "weekday", "period", name="uq_course_semester_weekday_period"),
    )
    op.create_index(op.f("ix_courses_id"), "courses", ["id"], unique=False)
    op.create_index(op.f("ix_courses_course_name"), "courses", ["course_name"], unique=False)
    op.create_index(op.f("ix_courses_semester"), "courses", ["semester"], unique=False)
    op.create_index(op.f("ix_courses_weekday"), "courses", ["weekday"], unique=False)
    op.create_index(op.f("ix_courses_period"), "courses", ["period"], unique=False)

    op.create_table(
        "course_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("session_number", sa.Integer(), nullable=False),
        sa.Column("session_date", sa.Date(), nullable=True),
        sa.Column("is_ondemand", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_intensive", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("intensive_group_code", sa.String(length=120), nullable=True),
        sa.Column("status_note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("course_id", "session_number", name="uq_course_session_number"),
    )
    op.create_index(op.f("ix_course_sessions_id"), "course_sessions", ["id"], unique=False)
    op.create_index(op.f("ix_course_sessions_course_id"), "course_sessions", ["course_id"], unique=False)
    op.create_index(op.f("ix_course_sessions_session_date"), "course_sessions", ["session_date"], unique=False)

    op.create_table(
        "calendar_overrides",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("target_date", sa.Date(), nullable=False),
        sa.Column("actual_weekday", sa.Integer(), nullable=False),
        sa.Column("applied_weekday", sa.Integer(), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("target_date", name="uq_calendar_override_target_date"),
    )
    op.create_index(op.f("ix_calendar_overrides_id"), "calendar_overrides", ["id"], unique=False)
    op.create_index(op.f("ix_calendar_overrides_target_date"), "calendar_overrides", ["target_date"], unique=False)

    op.create_table(
        "location_checks",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("course_session_id", sa.Integer(), nullable=True),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("accuracy", sa.Float(), nullable=True),
        sa.Column("source_status", location_source_status, nullable=False),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("raw_payload_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["course_session_id"], ["course_sessions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_location_checks_id"), "location_checks", ["id"], unique=False)
    op.create_index(op.f("ix_location_checks_course_session_id"), "location_checks", ["course_session_id"], unique=False)
    op.create_index(op.f("ix_location_checks_checked_at"), "location_checks", ["checked_at"], unique=False)

    op.create_table(
        "attendance_judgements",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("course_session_id", sa.Integer(), nullable=False),
        sa.Column("auto_status", attendance_status, nullable=False),
        sa.Column("final_status", attendance_status, nullable=True),
        sa.Column("nearest_distance_m", sa.Float(), nullable=True),
        sa.Column("reason_text", sa.Text(), nullable=False),
        sa.Column("decided_by", sa.Text(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["course_session_id"], ["course_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("course_session_id", name="uq_attendance_course_session"),
    )
    op.create_index(op.f("ix_attendance_judgements_id"), "attendance_judgements", ["id"], unique=False)
    op.create_index(
        op.f("ix_attendance_judgements_course_session_id"),
        "attendance_judgements",
        ["course_session_id"],
        unique=False,
    )

    op.create_table(
        "attendance_check_points",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("attendance_judgement_id", sa.Integer(), nullable=False),
        sa.Column("location_check_id", sa.Integer(), nullable=False),
        sa.Column("distance_m", sa.Float(), nullable=True),
        sa.Column("within_radius", sa.Boolean(), nullable=False),
        sa.Column("point_status", point_status, nullable=False),
        sa.Column("reason_text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["attendance_judgement_id"], ["attendance_judgements.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["location_check_id"], ["location_checks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_attendance_check_points_id"), "attendance_check_points", ["id"], unique=False)
    op.create_index(
        op.f("ix_attendance_check_points_attendance_judgement_id"),
        "attendance_check_points",
        ["attendance_judgement_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_attendance_check_points_location_check_id"),
        "attendance_check_points",
        ["location_check_id"],
        unique=False,
    )

    op.create_table(
        "system_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("key", sa.String(length=120), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key"),
    )
    op.create_index(op.f("ix_system_settings_id"), "system_settings", ["id"], unique=False)
    op.create_index(op.f("ix_system_settings_key"), "system_settings", ["key"], unique=False)

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("entity_type", sa.String(length=120), nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("before_json", sa.JSON(), nullable=True),
        sa.Column("after_json", sa.JSON(), nullable=True),
        sa.Column("operated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("operator_name", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_audit_logs_id"), "audit_logs", ["id"], unique=False)
    op.create_index(op.f("ix_audit_logs_entity_type"), "audit_logs", ["entity_type"], unique=False)
    op.create_index(op.f("ix_audit_logs_entity_id"), "audit_logs", ["entity_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_audit_logs_entity_id"), table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_entity_type"), table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_id"), table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index(op.f("ix_system_settings_key"), table_name="system_settings")
    op.drop_index(op.f("ix_system_settings_id"), table_name="system_settings")
    op.drop_table("system_settings")

    op.drop_index(op.f("ix_attendance_check_points_location_check_id"), table_name="attendance_check_points")
    op.drop_index(op.f("ix_attendance_check_points_attendance_judgement_id"), table_name="attendance_check_points")
    op.drop_index(op.f("ix_attendance_check_points_id"), table_name="attendance_check_points")
    op.drop_table("attendance_check_points")

    op.drop_index(op.f("ix_attendance_judgements_course_session_id"), table_name="attendance_judgements")
    op.drop_index(op.f("ix_attendance_judgements_id"), table_name="attendance_judgements")
    op.drop_table("attendance_judgements")

    op.drop_index(op.f("ix_location_checks_checked_at"), table_name="location_checks")
    op.drop_index(op.f("ix_location_checks_course_session_id"), table_name="location_checks")
    op.drop_index(op.f("ix_location_checks_id"), table_name="location_checks")
    op.drop_table("location_checks")

    op.drop_index(op.f("ix_calendar_overrides_target_date"), table_name="calendar_overrides")
    op.drop_index(op.f("ix_calendar_overrides_id"), table_name="calendar_overrides")
    op.drop_table("calendar_overrides")

    op.drop_index(op.f("ix_course_sessions_session_date"), table_name="course_sessions")
    op.drop_index(op.f("ix_course_sessions_course_id"), table_name="course_sessions")
    op.drop_index(op.f("ix_course_sessions_id"), table_name="course_sessions")
    op.drop_table("course_sessions")

    op.drop_index(op.f("ix_courses_period"), table_name="courses")
    op.drop_index(op.f("ix_courses_weekday"), table_name="courses")
    op.drop_index(op.f("ix_courses_semester"), table_name="courses")
    op.drop_index(op.f("ix_courses_course_name"), table_name="courses")
    op.drop_index(op.f("ix_courses_id"), table_name="courses")
    op.drop_table("courses")

    op.drop_index(op.f("ix_period_definitions_period_number"), table_name="period_definitions")
    op.drop_index(op.f("ix_period_definitions_id"), table_name="period_definitions")
    op.drop_table("period_definitions")

    op.drop_index(op.f("ix_classrooms_room_name"), table_name="classrooms")
    op.drop_index(op.f("ix_classrooms_building_name"), table_name="classrooms")
    op.drop_index(op.f("ix_classrooms_id"), table_name="classrooms")
    op.drop_table("classrooms")

    op.drop_index(op.f("ix_devices_id"), table_name="devices")
    op.drop_table("devices")

    bind = op.get_bind()
    attendance_status.drop(bind, checkfirst=True)
    location_source_status.drop(bind, checkfirst=True)
    point_status.drop(bind, checkfirst=True)
    semester_enum.drop(bind, checkfirst=True)

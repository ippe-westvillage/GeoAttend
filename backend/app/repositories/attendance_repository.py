from datetime import date, datetime

from sqlalchemy import and_, select
from sqlalchemy.orm import Session, joinedload

from app.models.attendance_check_point import AttendanceCheckPoint
from app.models.attendance_judgement import AttendanceJudgement
from app.models.audit_log import AuditLog
from app.models.course_session import CourseSession
from app.models.enums import AttendanceStatus


class AttendanceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_judgement_by_course_session(self, course_session_id: int) -> AttendanceJudgement | None:
        stmt = (
            select(AttendanceJudgement)
            .options(
                joinedload(AttendanceJudgement.course_session).joinedload(CourseSession.course),
                joinedload(AttendanceJudgement.check_points),
            )
            .where(AttendanceJudgement.course_session_id == course_session_id)
        )
        result = self.db.execute(stmt).unique()
        return result.scalars().one_or_none()

    def list_judgements(
        self,
        course_id: int | None = None,
        target_date: date | None = None,
    ) -> list[AttendanceJudgement]:
        stmt = (
            select(AttendanceJudgement)
            .options(
                joinedload(AttendanceJudgement.course_session).joinedload(CourseSession.course),
                joinedload(AttendanceJudgement.check_points),
            )
            .join(AttendanceJudgement.course_session)
            .order_by(CourseSession.session_date.desc().nulls_last(), CourseSession.session_number.desc())
        )
        conditions = []
        if course_id is not None:
            conditions.append(CourseSession.course_id == course_id)
        if target_date is not None:
            conditions.append(CourseSession.session_date == target_date)
        if conditions:
            stmt = stmt.where(and_(*conditions))
        result = self.db.execute(stmt).unique()
        return list(result.scalars().all())

    def upsert_judgement(self, judgement: AttendanceJudgement) -> AttendanceJudgement:
        self.db.add(judgement)
        self.db.commit()
        self.db.refresh(judgement)
        return judgement

    def add_check_point(self, point: AttendanceCheckPoint) -> AttendanceCheckPoint:
        self.db.add(point)
        self.db.commit()
        self.db.refresh(point)
        return point

    def write_audit_log(self, log: AuditLog) -> AuditLog:
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log

    def finalize(
        self,
        judgement: AttendanceJudgement,
        status: AttendanceStatus,
        operator: str,
        reason: str | None,
    ) -> AttendanceJudgement:
        before_state = {
            "final_status": judgement.final_status.value if judgement.final_status else None,
            "decided_by": judgement.decided_by,
            "decided_at": judgement.decided_at.isoformat() if judgement.decided_at else None,
        }

        judgement.final_status = status
        judgement.decided_by = operator
        judgement.decided_at = datetime.utcnow()

        after_state = {
            "final_status": status.value,
            "decided_by": operator,
            "reason": reason,
            "decided_at": judgement.decided_at.isoformat() if judgement.decided_at else None,
        }

        self.db.add(
            AuditLog(
                entity_type="attendance_judgements",
                entity_id=judgement.id,
                action="manual_finalize",
                before_json=before_state,
                after_json=after_state,
                operated_at=datetime.utcnow(),
                operator_name=operator,
            )
        )
        self.db.commit()
        self.db.refresh(judgement)
        return judgement

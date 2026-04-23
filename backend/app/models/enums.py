from enum import StrEnum


class SemesterEnum(StrEnum):
    SPRING = "spring"
    FALL = "fall"


class AttendanceStatus(StrEnum):
    PRESENT = "present"
    ABSENT = "absent"
    ONDEMAND = "ondemand"
    ALL_ONDEMAND = "all_ondemand"
    GPS_FAILED = "gps_failed"
    MANUAL_OVERRIDE_PRESENT = "manual_override_present"
    MANUAL_OVERRIDE_ABSENT = "manual_override_absent"
    MANUAL_OVERRIDE_ONDEMAND = "manual_override_ondemand"
    NOT_APPLICABLE = "not_applicable"
    NEEDS_REVIEW = "needs_review"


class LocationSourceStatus(StrEnum):
    SUCCESS = "success"
    GPS_FAILED = "gps_failed"
    AUTH_FAILED = "auth_failed"
    SESSION_EXPIRED = "session_expired"
    DEVICE_NOT_FOUND = "device_not_found"
    PAYLOAD_MISSING = "payload_missing"


class PointStatus(StrEnum):
    WITHIN_RADIUS = "within_radius"
    OUTSIDE_RADIUS = "outside_radius"
    GPS_FAILED = "gps_failed"
    NOT_APPLICABLE = "not_applicable"

from datetime import date

from app.models.calendar_override import CalendarOverride
from app.services.calendar_service import CalendarService


def test_calendar_config_defaults(client):
    response = client.get("/api/calendar/config")
    assert response.status_code == 200
    body = response.json()
    assert body["week_start"] == "sunday"
    assert body["long_breaks"] == []
    assert body["class_terms"] == []


def test_calendar_config_update_and_closed_days(client, db_session):
    update_response = client.put(
        "/api/calendar/config",
        json={
            "week_start": "monday",
            "class_terms": [
                {
                    "semester": "spring",
                    "start_date": "2026-04-08",
                    "end_date": "2026-07-31",
                    "note": "spring term",
                },
                {
                    "semester": "fall",
                    "start_date": "2026-10-01",
                    "end_date": "2027-01-31",
                    "note": "fall term",
                },
            ],
            "long_breaks": [
                {
                    "name": "夏季休暇",
                    "start_date": "2026-08-10",
                    "end_date": "2026-08-20",
                    "note": "campus closed",
                }
            ],
        },
    )
    assert update_response.status_code == 200
    updated = update_response.json()
    assert updated["week_start"] == "monday"
    assert len(updated["long_breaks"]) == 1
    assert updated["long_breaks"][0]["name"] == "夏季休暇"
    assert len(updated["class_terms"]) == 2
    assert updated["class_terms"][0]["semester"] == "fall"
    assert updated["class_terms"][1]["semester"] == "spring"

    config_response = client.get("/api/calendar/config")
    assert config_response.status_code == 200
    assert config_response.json()["week_start"] == "monday"

    closed_response = client.get(
        "/api/calendar/closed-days",
        params={"start_date": "2026-04-29", "end_date": "2026-05-05"},
    )
    assert closed_response.status_code == 200
    closed_days = closed_response.json()

    labels_by_date = {(item["target_date"], item["reason_type"]): item["label"] for item in closed_days}
    assert labels_by_date[("2026-04-29", "national_holiday")] == "昭和の日"
    assert labels_by_date[("2026-05-04", "national_holiday")] == "みどりの日"

    service = CalendarService(db_session)
    long_break_closed_days = service.list_closed_days(
        start_date=date(2026, 8, 12),
        end_date=date(2026, 8, 12),
    )
    labels_by_reason = {item.reason_type: item.label for item in long_break_closed_days}
    assert labels_by_reason["long_break"] == "夏季休暇"
    assert labels_by_reason["out_of_term"] == "授業期間外"


def test_calendar_service_override_opens_holiday(db_session):
    service = CalendarService(db_session)
    target = date(2026, 5, 4)  # みどりの日
    assert service.is_school_closed(target) is True

    db_session.add(
        CalendarOverride(
            target_date=target,
            actual_weekday=0,
            applied_weekday=0,
            note="Run Monday classes on holiday",
        )
    )
    db_session.commit()

    assert service.is_school_closed(target) is False


def test_calendar_service_treats_out_of_term_as_closed_even_with_override(client, db_session):
    client_payload = {
        "week_start": "sunday",
        "class_terms": [
            {
                "semester": "spring",
                "start_date": "2026-04-08",
                "end_date": "2026-07-31",
                "note": None,
            }
        ],
        "long_breaks": [],
    }

    update_response = client.put("/api/calendar/config", json=client_payload)
    assert update_response.status_code == 200

    service = CalendarService(db_session)
    target = date(2026, 4, 1)  # spring term starts at 2026-04-08
    assert service.is_school_closed(target) is True

    db_session.add(
        CalendarOverride(
            target_date=target,
            actual_weekday=2,
            applied_weekday=0,
            note="override should not open out-of-term day",
        )
    )
    db_session.commit()

    assert service.is_school_closed(target) is True

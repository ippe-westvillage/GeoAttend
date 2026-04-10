def test_classroom_and_course_crud(client):
    course_resp = client.post(
        "/api/courses",
        json={
            "course_name": "Databases",
            "semester": "spring",
            "weekday": 0,
            "period": 1,
            "classroom_id": None,
            "building_name": "10号館",
            "room_name": "10201教室",
            "latitude": 35.0706433,
            "longitude": 135.7580974,
            "is_all_ondemand": False,
            "total_sessions": 15,
        },
    )
    assert course_resp.status_code == 201
    course_id = course_resp.json()["id"]

    list_resp = client.get("/api/courses")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    update_resp = client.put(
        f"/api/courses/{course_id}",
        json={"course_name": "Advanced Databases"},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["course_name"] == "Advanced Databases"

    delete_resp = client.delete(f"/api/courses/{course_id}")
    assert delete_resp.status_code == 200


def test_course_period_range_conflict(client):
    first_resp = client.post(
        "/api/courses",
        json={
            "course_name": "Networks",
            "semester": "spring",
            "weekday": 0,
            "period": 3,
            "period_count": 2,
            "classroom_id": None,
            "building_name": "10号館",
            "room_name": "10201教室",
            "latitude": 35.0706433,
            "longitude": 135.7580974,
            "is_all_ondemand": False,
            "total_sessions": 14,
        },
    )
    assert first_resp.status_code == 201

    second_resp = client.post(
        "/api/courses",
        json={
            "course_name": "AI",
            "semester": "spring",
            "weekday": 0,
            "period": 4,
            "period_count": 1,
            "classroom_id": None,
            "building_name": "10号館",
            "room_name": "10202教室",
            "latitude": 35.0706433,
            "longitude": 135.7580974,
            "is_all_ondemand": False,
            "total_sessions": 14,
        },
    )
    assert second_resp.status_code == 409

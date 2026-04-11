def test_weekdays_includes_sunday(client):
    response = client.get("/api/meta/weekdays")
    assert response.status_code == 200
    weekdays = response.json()
    values = [item["value"] for item in weekdays]
    assert values == [0, 1, 2, 3, 4, 5, 6]

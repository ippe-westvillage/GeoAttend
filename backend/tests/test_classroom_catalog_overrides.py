from sqlalchemy import text


def test_catalog_coordinate_override_flow(client):
    initial_catalog_resp = client.get("/api/classrooms/catalog")
    assert initial_catalog_resp.status_code == 200
    initial_catalog = initial_catalog_resp.json()

    building_name = "10号館"
    initial_item = next(item for item in initial_catalog["buildings"] if item["building_name"] == building_name)
    original_lat = initial_item["latitude"]
    original_lon = initial_item["longitude"]

    update_resp = client.put(
        f"/api/classrooms/buildings/{building_name}/coordinates",
        json={"latitude": 35.1234567, "longitude": 135.7654321},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["is_overridden"] is True

    merged_catalog_resp = client.get("/api/classrooms/catalog")
    assert merged_catalog_resp.status_code == 200
    merged_catalog = merged_catalog_resp.json()
    merged_item = next(item for item in merged_catalog["buildings"] if item["building_name"] == building_name)
    assert merged_item["latitude"] == 35.1234567
    assert merged_item["longitude"] == 135.7654321

    reset_resp = client.delete(f"/api/classrooms/buildings/{building_name}/coordinates")
    assert reset_resp.status_code == 200
    assert reset_resp.json()["is_overridden"] is False

    reset_catalog_resp = client.get("/api/classrooms/catalog")
    assert reset_catalog_resp.status_code == 200
    reset_catalog = reset_catalog_resp.json()
    reset_item = next(item for item in reset_catalog["buildings"] if item["building_name"] == building_name)
    assert reset_item["latitude"] == original_lat
    assert reset_item["longitude"] == original_lon


def test_catalog_works_even_if_override_table_missing(client, db_session):
    db_session.execute(text("DROP TABLE IF EXISTS building_coordinate_overrides"))
    db_session.commit()

    response = client.get("/api/classrooms/catalog")
    assert response.status_code == 200
    payload = response.json()
    assert payload["buildings"]

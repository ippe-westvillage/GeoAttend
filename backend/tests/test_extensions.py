from app.core.config import get_settings


def test_extensions_endpoint_returns_flags(client):
    response = client.get("/api/extensions")
    assert response.status_code == 200
    payload = response.json()
    assert any(item["key"] == "kyoto_su" for item in payload)
    kyoto = next(item for item in payload if item["key"] == "kyoto_su")
    assert kyoto["enabled"] is True


def test_kyoto_extension_endpoints_return_404_when_disabled(client):
    settings = get_settings()
    original = settings.enabled_extensions
    settings.enabled_extensions = ""
    try:
        catalog_resp = client.get("/api/classrooms/catalog")
        syllabus_resp = client.get("/api/syllabus/options")
    finally:
        settings.enabled_extensions = original

    assert catalog_resp.status_code == 404
    assert syllabus_resp.status_code == 404

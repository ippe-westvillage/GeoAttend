from datetime import datetime, timezone

from app.schemas.campus_catalog import BuildingCatalogItem, CampusCatalogRead
from app.services.campus_catalog_service import CampusCatalogService


def test_parse_buildings_and_rooms():
    service = CampusCatalogService()

    campus_js = """
    function addTable() {
      posi=`
      10号館;168,72;35.070643358335770,135.75809746736422
      神山ホール;127,186;35.071253321161954,135.75667719410043
      `;
      data=``;
    }
    """
    room_html = """
    <script>
    function addTable() {
      var data=`
      10201教室;10号館 2F
      10202教室;10号館 2F
      第1セミナー室;神山ホール 3F
      `;
    }
    </script>
    """

    buildings = service._parse_buildings(campus_js)
    rooms_by_building = service._parse_rooms_by_building(room_html)

    assert [item.building_name for item in buildings] == ["10号館", "神山ホール"]
    assert buildings[0].latitude == 35.07064335833577
    assert rooms_by_building["10号館"] == ["10201教室", "10202教室"]
    assert rooms_by_building["神山ホール"] == ["第1セミナー室"]


def test_catalog_endpoint_returns_catalog(client, monkeypatch):
    catalog = CampusCatalogRead(
        source="snapshot",
        fetched_at=datetime.now(timezone.utc),
        buildings=[
            BuildingCatalogItem(
                building_name="10号館",
                latitude=35.07064335833577,
                longitude=135.75809746736422,
                map_link_url="https://maps.google.co.jp/maps?q=35.07064335833577,135.75809746736422&ll=35.07064335833577,135.75809746736422&z=18",
            )
        ],
        rooms_by_building={"10号館": ["10201教室"]},
    )
    monkeypatch.setattr(CampusCatalogService, "get_catalog", lambda self, force_refresh=False: catalog)

    response = client.get("/api/classrooms/catalog")
    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "snapshot"
    assert payload["buildings"][0]["building_name"] == "10号館"
    assert payload["rooms_by_building"]["10号館"] == ["10201教室"]

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Lock
from urllib.error import URLError
from urllib.request import urlopen

from fastapi import HTTPException, status

from app.core.config import get_settings
from app.schemas.campus_catalog import BuildingCatalogItem, CampusCatalogRead

CAMPUSMAP_JS_URL = "https://jvweb.kyoto-su.ac.jp/s/campusmap/campusmap.js?0021"
ROOMSEARCH_URL = "https://jvweb.kyoto-su.ac.jp/s/campusmap/roomsearch.html?v=a13"
_DATA_ASSIGN_RE = re.compile(r"(data|posi)\s*=\s*`([\s\S]*?)`\s*;", re.MULTILINE)
_ROOM_DATA_RE = re.compile(r"var\s+data\s*=\s*`([\s\S]*?)`\s*;", re.MULTILINE)


class CampusCatalogService:
    _cache: CampusCatalogRead | None = None
    _cache_expires_at: datetime | None = None
    _lock = Lock()

    def __init__(self, cache_ttl_minutes: int = 360) -> None:
        self.cache_ttl_minutes = cache_ttl_minutes
        settings = get_settings()
        if settings.campus_catalog_snapshot_path:
            self.snapshot_path = Path(settings.campus_catalog_snapshot_path)
        else:
            self.snapshot_path = Path(__file__).resolve().parents[1] / "data" / "kyoto_su_campus_catalog.json"

    def get_catalog(self, force_refresh: bool = False) -> CampusCatalogRead:
        now = datetime.now(timezone.utc)
        with self._lock:
            if (
                not force_refresh
                and self._cache is not None
                and self._cache_expires_at is not None
                and now < self._cache_expires_at
            ):
                return self._cache

        try:
            catalog = self._load_from_remote()
        except Exception:
            catalog = self._load_from_snapshot()
            if catalog is None:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Failed to load classroom catalog from Kyoto-SU campus map.",
                ) from None

        with self._lock:
            self._cache = catalog
            self._cache_expires_at = now + timedelta(minutes=self.cache_ttl_minutes)
        return catalog

    def _load_from_remote(self) -> CampusCatalogRead:
        campus_js = self._fetch_text(CAMPUSMAP_JS_URL)
        room_html = self._fetch_text(ROOMSEARCH_URL)
        catalog = self._build_catalog(campus_js=campus_js, room_html=room_html, source="remote")
        self._write_snapshot(catalog)
        return catalog

    def _load_from_snapshot(self) -> CampusCatalogRead | None:
        if not self.snapshot_path.exists():
            return None
        payload = json.loads(self.snapshot_path.read_text(encoding="utf-8"))
        return CampusCatalogRead(**payload)

    def _write_snapshot(self, catalog: CampusCatalogRead) -> None:
        self.snapshot_path.parent.mkdir(parents=True, exist_ok=True)
        self.snapshot_path.write_text(
            json.dumps(catalog.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _fetch_text(self, url: str) -> str:
        try:
            with urlopen(url, timeout=15) as response:
                return response.read().decode("utf-8", errors="ignore")
        except URLError as exc:
            raise RuntimeError(f"Failed to fetch {url}: {exc}") from exc

    def _build_catalog(self, campus_js: str, room_html: str, source: str) -> CampusCatalogRead:
        buildings = self._parse_buildings(campus_js)
        rooms_by_building = self._parse_rooms_by_building(room_html)

        return CampusCatalogRead(
            source=source,
            fetched_at=datetime.now(timezone.utc),
            buildings=buildings,
            rooms_by_building=rooms_by_building,
        )

    def _parse_buildings(self, campus_js: str) -> list[BuildingCatalogItem]:
        matches = _DATA_ASSIGN_RE.findall(campus_js)
        posi_content = next((content for name, content in matches if name == "posi"), None)
        if not posi_content:
            raise RuntimeError("Campus map JS does not contain building position data.")

        buildings: list[BuildingCatalogItem] = []
        for raw_line in posi_content.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            parts = [part.strip() for part in line.split(";")]
            if len(parts) < 3:
                continue

            building_name = parts[0]
            latlon_text = parts[2]
            latlon = [value.strip() for value in latlon_text.split(",")]
            if len(latlon) != 2:
                continue

            latitude = float(latlon[0])
            longitude = float(latlon[1])
            map_link_url = (
                f"https://maps.google.co.jp/maps?q={latitude},{longitude}&ll={latitude},{longitude}&z=18"
            )
            buildings.append(
                BuildingCatalogItem(
                    building_name=building_name,
                    latitude=latitude,
                    longitude=longitude,
                    map_link_url=map_link_url,
                )
            )

        return sorted(buildings, key=lambda item: item.building_name)

    def _parse_rooms_by_building(self, room_html: str) -> dict[str, list[str]]:
        match = _ROOM_DATA_RE.search(room_html)
        if match is None:
            raise RuntimeError("Room search HTML does not contain room data.")

        building_to_rooms: dict[str, set[str]] = {}
        for raw_line in match.group(1).splitlines():
            line = raw_line.strip()
            if not line:
                continue
            parts = [part.strip() for part in line.split(";")]
            if len(parts) < 2:
                continue

            room_name = parts[0]
            building_and_floor = parts[1]
            tokens = building_and_floor.split()
            if len(tokens) < 2:
                continue

            building_name = " ".join(tokens[:-1])
            if building_name not in building_to_rooms:
                building_to_rooms[building_name] = set()
            building_to_rooms[building_name].add(room_name)

        return {
            building_name: sorted(room_names)
            for building_name, room_names in sorted(building_to_rooms.items(), key=lambda pair: pair[0])
        }

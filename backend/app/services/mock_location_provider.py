from app.core.config import get_settings
from app.models.enums import LocationSourceStatus
from app.services.location_provider import LocationFetchResult, LocationProvider


class MockLocationProvider(LocationProvider):
    def __init__(self) -> None:
        self.settings = get_settings()

    def provider_name(self) -> str:
        return "mock"

    def status(self) -> dict:
        return {
            "provider": self.provider_name(),
            "authenticated": True,
            "requires_2fa": False,
            "selected_device_id": self.settings.pyicloud_device_id,
            "message": "Mock provider is active",
        }

    def authenticate(self, apple_id: str | None = None, password: str | None = None) -> dict:
        return self.status()

    def submit_2fa(self, code: str) -> dict:
        return self.status()

    def get_location(self) -> LocationFetchResult:
        return LocationFetchResult(
            status=LocationSourceStatus.SUCCESS,
            latitude=self.settings.mock_latitude,
            longitude=self.settings.mock_longitude,
            accuracy=10.0,
            raw_payload={"source": "mock"},
        )

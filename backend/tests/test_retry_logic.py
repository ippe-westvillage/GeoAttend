from app.models.enums import LocationSourceStatus
from app.services.location_provider import LocationFetchResult, LocationProvider
from app.services.pyicloud_services import PyiCloudLocationService


class FlakyProvider(LocationProvider):
    def __init__(self):
        self.count = 0

    def provider_name(self) -> str:
        return "flaky"

    def status(self) -> dict:
        return {
            "provider": "flaky",
            "authenticated": True,
            "requires_2fa": False,
            "selected_device_id": None,
            "message": "ok",
        }

    def authenticate(self, apple_id=None, password=None) -> dict:
        return self.status()

    def submit_2fa(self, code: str) -> dict:
        return self.status()

    def get_location(self) -> LocationFetchResult:
        self.count += 1
        if self.count == 1:
            return LocationFetchResult(status=LocationSourceStatus.GPS_FAILED, error_message="fail once")
        return LocationFetchResult(
            status=LocationSourceStatus.SUCCESS,
            latitude=35.0,
            longitude=135.0,
            accuracy=5.0,
        )


class AlwaysFailProvider(FlakyProvider):
    def get_location(self) -> LocationFetchResult:
        self.count += 1
        return LocationFetchResult(status=LocationSourceStatus.GPS_FAILED, error_message="always fail")


def test_retry_succeeds_on_second_try():
    service = PyiCloudLocationService(provider=FlakyProvider())
    result = service.get_current_location_with_retry(retry_count=1)
    assert result.retry_count == 1
    assert result.result.is_success


def test_retry_fails_after_limit():
    service = PyiCloudLocationService(provider=AlwaysFailProvider())
    result = service.get_current_location_with_retry(retry_count=1)
    assert result.retry_count == 1
    assert not result.result.is_success

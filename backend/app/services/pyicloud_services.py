from dataclasses import dataclass

from app.core.config import get_settings
from app.services.location_provider import LocationFetchResult, LocationProvider
from app.services.mock_location_provider import MockLocationProvider
from app.services.pyicloud_provider import PyiCloudProvider


@dataclass
class RetryFetchResult:
    result: LocationFetchResult
    retry_count: int


class ProviderFactory:
    _provider: LocationProvider | None = None

    @classmethod
    def get_provider(cls) -> LocationProvider:
        settings = get_settings()
        if cls._provider is not None:
            return cls._provider

        if settings.location_provider == "pyicloud":
            cls._provider = PyiCloudProvider()
            return cls._provider

        cls._provider = MockLocationProvider()
        return cls._provider


class PyiCloudAuthService:
    def __init__(self, provider: LocationProvider | None = None) -> None:
        self.provider = provider or ProviderFactory.get_provider()

    def get_status(self) -> dict:
        return self.provider.status()

    def login(self, apple_id: str, password: str) -> dict:
        return self.provider.authenticate(apple_id=apple_id, password=password)

    def submit_2fa(self, code: str) -> dict:
        return self.provider.submit_2fa(code)


class PyiCloudLocationService:
    def __init__(self, provider: LocationProvider | None = None) -> None:
        self.provider = provider or ProviderFactory.get_provider()

    def get_current_location_with_retry(self, retry_count: int) -> RetryFetchResult:
        last_result = None
        for attempt in range(retry_count + 1):
            result = self.provider.get_location()
            if result.is_success:
                return RetryFetchResult(result=result, retry_count=attempt)
            last_result = result

        assert last_result is not None
        return RetryFetchResult(result=last_result, retry_count=retry_count)

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.models.enums import LocationSourceStatus


@dataclass
class LocationFetchResult:
    status: LocationSourceStatus
    latitude: float | None = None
    longitude: float | None = None
    accuracy: float | None = None
    raw_payload: dict | None = None
    error_message: str | None = None

    @property
    def is_success(self) -> bool:
        return (
            self.status == LocationSourceStatus.SUCCESS
            and self.latitude is not None
            and self.longitude is not None
        )


class LocationProvider(ABC):
    @abstractmethod
    def provider_name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def status(self) -> dict:
        raise NotImplementedError

    @abstractmethod
    def authenticate(self, apple_id: str | None = None, password: str | None = None) -> dict:
        raise NotImplementedError

    @abstractmethod
    def submit_2fa(self, code: str) -> dict:
        raise NotImplementedError

    @abstractmethod
    def get_location(self) -> LocationFetchResult:
        raise NotImplementedError

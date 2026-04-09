from app.models.enums import LocationSourceStatus
from app.services.pyicloud_provider import PyiCloudProvider


class DeviceWithLocationProperty:
    def __init__(self, payload):
        self.location = payload


class DeviceWithLocationMethod:
    def __init__(self, payload):
        self._payload = payload

    def location(self):
        return self._payload


def build_provider_with_device(device):
    provider = PyiCloudProvider()
    provider._ensure_authenticated = lambda: {"authenticated": True}
    provider._select_device = lambda: device
    return provider


def test_get_location_supports_property_accessor():
    payload = {"latitude": 35.0, "longitude": 135.0, "horizontalAccuracy": 12.5}
    provider = build_provider_with_device(DeviceWithLocationProperty(payload))

    result = provider.get_location()

    assert result.status == LocationSourceStatus.SUCCESS
    assert result.latitude == 35.0
    assert result.longitude == 135.0
    assert result.accuracy == 12.5


def test_get_location_supports_method_accessor():
    payload = {"latitude": 35.1, "longitude": 135.1, "horizontalAccuracy": 8.0}
    provider = build_provider_with_device(DeviceWithLocationMethod(payload))

    result = provider.get_location()

    assert result.status == LocationSourceStatus.SUCCESS
    assert result.latitude == 35.1
    assert result.longitude == 135.1
    assert result.accuracy == 8.0


def test_get_location_with_none_payload_returns_payload_missing():
    provider = build_provider_with_device(DeviceWithLocationProperty(None))

    result = provider.get_location()

    assert result.status == LocationSourceStatus.PAYLOAD_MISSING
    assert result.error_message == "Location payload is empty"

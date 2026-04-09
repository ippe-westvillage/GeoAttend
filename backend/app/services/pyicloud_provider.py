import logging
from pathlib import Path

from app.core.config import get_settings
from app.models.enums import LocationSourceStatus
from app.services.location_provider import LocationFetchResult, LocationProvider

logger = logging.getLogger(__name__)


class PyiCloudProvider(LocationProvider):
    def __init__(self) -> None:
        self.settings = get_settings()
        self._api = None
        self._authenticated = False

    def provider_name(self) -> str:
        return "pyicloud"

    def _session_dir(self) -> Path:
        path = self.settings.pyicloud_session_path
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _new_api(self, apple_id: str, password: str):
        try:
            from pyicloud import PyiCloudService

            session_dir = self._session_dir()
            try:
                return PyiCloudService(
                    apple_id,
                    password,
                    cookie_directory=str(session_dir),
                    session_directory=str(session_dir),
                )
            except TypeError:
                return PyiCloudService(apple_id, password, cookie_directory=str(session_dir))
        except Exception as exc:
            logger.exception("Failed to initialize PyiCloud client")
            raise RuntimeError(f"Failed to initialize PyiCloud client: {exc}") from exc

    def authenticate(self, apple_id: str | None = None, password: str | None = None) -> dict:
        apple = apple_id or self.settings.pyicloud_apple_id
        pwd = password or self.settings.pyicloud_password
        if not apple or not pwd:
            self._authenticated = False
            return {
                "provider": self.provider_name(),
                "authenticated": False,
                "requires_2fa": False,
                "selected_device_id": self.settings.pyicloud_device_id,
                "message": "Apple ID or password is not configured",
            }

        try:
            self._api = self._new_api(apple, pwd)
        except Exception as exc:
            self._api = None
            self._authenticated = False
            message = str(exc)
            if "Failed to resolve" in message or "NameResolutionError" in message:
                message = "Failed to reach Apple iCloud. Check DNS/network from backend container."
            return {
                "provider": self.provider_name(),
                "authenticated": False,
                "requires_2fa": False,
                "selected_device_id": self.settings.pyicloud_device_id,
                "message": f"Authentication failed: {message}",
            }

        if getattr(self._api, "requires_2fa", False):
            self._authenticated = False
            return {
                "provider": self.provider_name(),
                "authenticated": False,
                "requires_2fa": True,
                "selected_device_id": self.settings.pyicloud_device_id,
                "message": "2FA required",
            }

        self._authenticated = True
        return {
            "provider": self.provider_name(),
            "authenticated": True,
            "requires_2fa": False,
            "selected_device_id": self.settings.pyicloud_device_id,
            "message": "Authenticated",
        }

    def submit_2fa(self, code: str) -> dict:
        if self._api is None:
            return {
                "provider": self.provider_name(),
                "authenticated": False,
                "requires_2fa": True,
                "selected_device_id": self.settings.pyicloud_device_id,
                "message": "Authenticate first",
            }

        try:
            valid = self._api.validate_2fa_code(code)
            if not valid:
                return {
                    "provider": self.provider_name(),
                    "authenticated": False,
                    "requires_2fa": True,
                    "selected_device_id": self.settings.pyicloud_device_id,
                    "message": "Invalid 2FA code",
                }
            if self.settings.pyicloud_trust_session:
                try:
                    self._api.trust_session()
                except Exception:
                    logger.exception("trust_session failed")
            self._authenticated = True
            return {
                "provider": self.provider_name(),
                "authenticated": True,
                "requires_2fa": False,
                "selected_device_id": self.settings.pyicloud_device_id,
                "message": "2FA verified",
            }
        except Exception as exc:
            logger.exception("2FA submit failed")
            return {
                "provider": self.provider_name(),
                "authenticated": False,
                "requires_2fa": True,
                "selected_device_id": self.settings.pyicloud_device_id,
                "message": f"2FA submission failed: {exc}",
            }

    def _ensure_authenticated(self) -> dict:
        if self._api is not None and self._authenticated:
            return self.status()
        return self.authenticate()

    def status(self) -> dict:
        if self._api is None:
            return {
                "provider": self.provider_name(),
                "authenticated": False,
                "requires_2fa": False,
                "selected_device_id": self.settings.pyicloud_device_id,
                "message": "Not authenticated",
            }
        return {
            "provider": self.provider_name(),
            "authenticated": self._authenticated,
            "requires_2fa": bool(getattr(self._api, "requires_2fa", False)),
            "selected_device_id": self.settings.pyicloud_device_id,
            "message": "Ready" if self._authenticated else "Authentication incomplete",
        }

    def _select_device(self):
        if self._api is None:
            return None
        devices = getattr(self._api, "devices", [])
        if not devices:
            return None

        target_id = self.settings.pyicloud_device_id
        if target_id:
            for device in devices:
                if str(device.data.get("id")) == target_id:
                    return device

        return devices[0]

    def _device_location_payload(self, device):
        # pyicloud versions differ: `location` can be a property or a method.
        location_accessor = getattr(device, "location", None)
        if callable(location_accessor):
            return location_accessor()
        return location_accessor

    def get_location(self) -> LocationFetchResult:
        state = self._ensure_authenticated()
        if not state["authenticated"]:
            if state.get("requires_2fa"):
                return LocationFetchResult(
                    status=LocationSourceStatus.SESSION_EXPIRED,
                    error_message=state["message"],
                )
            return LocationFetchResult(
                status=LocationSourceStatus.AUTH_FAILED,
                error_message=state["message"],
            )

        device = self._select_device()
        if device is None:
            return LocationFetchResult(
                status=LocationSourceStatus.DEVICE_NOT_FOUND,
                error_message="No iPhone device found",
            )

        try:
            payload = self._device_location_payload(device)
            if not payload:
                return LocationFetchResult(
                    status=LocationSourceStatus.PAYLOAD_MISSING,
                    error_message="Location payload is empty",
                )

            lat = payload.get("latitude")
            lon = payload.get("longitude")
            if lat is None or lon is None:
                return LocationFetchResult(
                    status=LocationSourceStatus.PAYLOAD_MISSING,
                    raw_payload=payload,
                    error_message="Latitude or longitude missing",
                )

            return LocationFetchResult(
                status=LocationSourceStatus.SUCCESS,
                latitude=float(lat),
                longitude=float(lon),
                accuracy=float(payload.get("horizontalAccuracy", 0.0)),
                raw_payload=payload,
            )
        except Exception as exc:
            logger.exception("Failed to fetch location")
            return LocationFetchResult(
                status=LocationSourceStatus.GPS_FAILED,
                error_message=f"Failed to fetch location: {exc}",
            )

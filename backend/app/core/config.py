from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="APP_LOG_LEVEL")
    timezone: str = Field(default="Asia/Tokyo", alias="APP_TIMEZONE")

    database_url: str = Field(
        default="postgresql+psycopg://classattend:classattend_pass@postgres:5432/classattend",
        alias="DATABASE_URL",
    )

    period_buffer_minutes: int = Field(default=5, alias="APP_PERIOD_BUFFER_MINUTES")
    gps_interval_minutes: int = Field(default=10, alias="APP_GPS_INTERVAL_MINUTES")
    gps_retry_count: int = Field(default=1, alias="APP_GPS_RETRY_COUNT")
    attendance_radius_m: float = Field(default=50.0, alias="APP_ATTENDANCE_RADIUS_M")

    auth_username: str = Field(default="admin", alias="APP_AUTH_USERNAME")
    auth_password: str = Field(default="change_me", alias="APP_AUTH_PASSWORD")
    operator_name: str = Field(default="system", alias="APP_OPERATOR_NAME")

    pyicloud_session_dir: str = Field(default="/data/pyicloud", alias="APP_PYICLOUD_SESSION_DIR")
    log_dir: str = Field(default="/data/logs", alias="APP_LOG_DIR")

    pyicloud_apple_id: str | None = Field(default=None, alias="PYICLOUD_APPLE_ID")
    pyicloud_password: str | None = Field(default=None, alias="PYICLOUD_PASSWORD")
    pyicloud_device_id: str | None = Field(default=None, alias="PYICLOUD_DEVICE_ID")
    pyicloud_trust_session: bool = Field(default=True, alias="PYICLOUD_TRUST_SESSION")

    location_provider: str = Field(default="mock", alias="LOCATION_PROVIDER")
    mock_latitude: float = Field(default=35.0722, alias="MOCK_LATITUDE")
    mock_longitude: float = Field(default=135.7587, alias="MOCK_LONGITUDE")

    frontend_origin: str = Field(default="http://localhost:3000", alias="FRONTEND_ORIGIN")
    enabled_extensions: str = Field(default="", alias="APP_ENABLED_EXTENSIONS")
    campus_catalog_snapshot_path: str | None = Field(
        default=None,
        alias="APP_CAMPUS_CATALOG_SNAPSHOT_PATH",
    )

    @property
    def pyicloud_session_path(self) -> Path:
        path = Path(self.pyicloud_session_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def app_log_path(self) -> Path:
        path = Path(self.log_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def enabled_extensions_set(self) -> set[str]:
        return {
            token.strip().lower()
            for token in self.enabled_extensions.split(",")
            if token.strip()
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

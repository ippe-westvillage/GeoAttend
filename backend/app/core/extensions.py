from dataclasses import dataclass

from fastapi import HTTPException, status

from app.core.config import get_settings

EXTENSION_KYOTO_SU = "kyoto_su"


@dataclass(frozen=True)
class ExtensionDescriptor:
    key: str
    label: str
    description: str
    capabilities: list[str]


_SUPPORTED_EXTENSIONS: list[ExtensionDescriptor] = [
    ExtensionDescriptor(
        key=EXTENSION_KYOTO_SU,
        label="Kyoto Sangyo University Pack",
        description="Campus catalog and syllabus helper APIs for Kyoto Sangyo University",
        capabilities=["campus_catalog", "syllabus_search"],
    ),
]


def is_extension_enabled(extension_key: str) -> bool:
    settings = get_settings()
    return extension_key.lower() in settings.enabled_extensions_set


def require_extension(extension_key: str) -> None:
    if is_extension_enabled(extension_key):
        return
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Extension '{extension_key}' is not enabled",
    )


def list_supported_extensions() -> list[ExtensionDescriptor]:
    return _SUPPORTED_EXTENSIONS

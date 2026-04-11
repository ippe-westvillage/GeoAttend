from fastapi import APIRouter, Depends

from app.core.extensions import is_extension_enabled, list_supported_extensions
from app.core.security import basic_auth
from app.schemas.extensions import ExtensionRead

router = APIRouter(prefix="/extensions", tags=["extensions"], dependencies=[Depends(basic_auth)])


@router.get("", response_model=list[ExtensionRead])
def list_extensions():
    return [
        ExtensionRead(
            key=descriptor.key,
            label=descriptor.label,
            description=descriptor.description,
            capabilities=descriptor.capabilities,
            enabled=is_extension_enabled(descriptor.key),
        )
        for descriptor in list_supported_extensions()
    ]

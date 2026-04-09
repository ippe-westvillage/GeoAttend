from fastapi import APIRouter, Depends

from app.core.security import basic_auth
from app.schemas.pyicloud import PyiCloud2FARequest, PyiCloudLoginRequest, PyiCloudStatusResponse
from app.services.pyicloud_services import PyiCloudAuthService

router = APIRouter(prefix="/pyicloud", tags=["pyicloud"], dependencies=[Depends(basic_auth)])


@router.get("/status", response_model=PyiCloudStatusResponse)
def status() -> PyiCloudStatusResponse:
    service = PyiCloudAuthService()
    return PyiCloudStatusResponse(**service.get_status())


@router.post("/login", response_model=PyiCloudStatusResponse)
def login(payload: PyiCloudLoginRequest) -> PyiCloudStatusResponse:
    service = PyiCloudAuthService()
    return PyiCloudStatusResponse(**service.login(payload.apple_id, payload.password))


@router.post("/2fa", response_model=PyiCloudStatusResponse)
def submit_2fa(payload: PyiCloud2FARequest) -> PyiCloudStatusResponse:
    service = PyiCloudAuthService()
    return PyiCloudStatusResponse(**service.submit_2fa(payload.code))

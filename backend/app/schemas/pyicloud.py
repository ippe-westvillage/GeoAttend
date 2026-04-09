from pydantic import BaseModel


class PyiCloudStatusResponse(BaseModel):
    provider: str
    authenticated: bool
    requires_2fa: bool
    selected_device_id: str | None
    message: str


class PyiCloudLoginRequest(BaseModel):
    apple_id: str
    password: str


class PyiCloud2FARequest(BaseModel):
    code: str

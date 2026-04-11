from pydantic import BaseModel, Field


class ExtensionRead(BaseModel):
    key: str = Field(min_length=1, max_length=120)
    label: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=500)
    capabilities: list[str] = Field(default_factory=list)
    enabled: bool

"""Configuration Pydantic schemas."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ConfigBase(BaseModel):
    """Base config schema."""

    key: str = Field(..., max_length=100, description="Config key")
    value: str = Field(..., description="Config value")


class ConfigCreate(ConfigBase):
    """Schema for creating a config entry."""

    pass


class ConfigUpdate(BaseModel):
    """Schema for updating a config entry."""

    value: str = Field(..., description="Config value")


class ConfigResponse(ConfigBase):
    """Schema for config in response."""

    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConfigListResponse(BaseModel):
    """Schema for config list."""

    items: list[ConfigResponse]
    total: int


class OllamaModelResponse(BaseModel):
    """Schema for Ollama model."""

    name: str
    size: str | None = None
    modified_at: str | None = None


class OllamaStatusResponse(BaseModel):
    """Schema for Ollama status."""

    available: bool
    host: str
    models: list[OllamaModelResponse] = Field(default_factory=list)
    error: str | None = None

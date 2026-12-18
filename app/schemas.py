"""Pydantic v2 request and response schemas for the API."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    """Credentials required to obtain an authentication token."""

    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    """Authentication token response payload."""

    access_token: str
    token_type: str = "bearer"
    expires_at: datetime


class TaskTypeInfo(BaseModel):
    """Metadata and JSON schemas describing a registered task type."""

    name: str
    description: str
    input_schema: dict[str, Any]
    result_schema: dict[str, Any]


class TaskRunCreate(BaseModel):
    """Payload to launch a new task execution."""

    task_type: str = Field(..., description="Registered task identifier.")
    params: dict[str, Any] = Field(
        default_factory=dict,
        description="Input parameters matching the task input schema.",
    )


class TaskRunSummary(BaseModel):
    """Summary information about a launched task run."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    task_type: str
    status: str
    created_at: datetime
    finished_at: datetime | None = None


class TaskRunDetail(BaseModel):
    """Detailed view of a task run including result or error information."""

    id: int
    task_type: str
    status: str
    params: dict[str, Any]
    created_at: datetime
    finished_at: datetime | None = None
    error_message: str | None = None
    result: dict[str, Any] | None = None
    result_file_path: str | None = None
    download_url: str | None = None

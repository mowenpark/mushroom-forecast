"""Common schemas used across the application."""

from typing import Optional

from pydantic import BaseModel


class HealthCheck(BaseModel):
    """Health check response."""
    status: str
    version: str
    database: str
    cache: str


class ErrorResponse(BaseModel):
    """Error response schema."""
    detail: str
    error_code: Optional[str] = None


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    task_id: Optional[str] = None

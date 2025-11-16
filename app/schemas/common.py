"""Common schemas used across the application."""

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
    error_code: str = None


class MessageResponse(BaseModel):
    """Generic message response."""
    message: str
    task_id: str = None

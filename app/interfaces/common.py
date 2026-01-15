"""
Common Interfaces and Schemas

Shared type definitions used across the application.
"""

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field


class HTTPStatus(int, Enum):
    """HTTP status codes"""

    OK = 200
    CREATED = 201
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    FORBIDDEN = 403
    NOT_FOUND = 404
    INTERNAL_SERVER_ERROR = 500


class ResponseMessage(str, Enum):
    """Standard response messages"""

    # Success messages
    USER_CREATED = "User created successfully"
    LOGIN_SUCCESS = "Login successful"
    LOGOUT_SUCCESS = "Logout successful"
    PASSWORD_RESET_SUCCESS = "Password reset successfully"
    OTP_SENT = "OTP sent to your email"
    USERS_RETRIEVED = "Users retrieved successfully"
    PROFILE_RETRIEVED = "Profile retrieved successfully"
    OAUTH_SUCCESS = "OAuth authentication successful"

    # Error messages
    USER_EXISTS = "User with this email already exists"
    INVALID_CREDENTIALS = "Invalid email or password"
    USER_NOT_FOUND = "User not found"
    INVALID_TOKEN = "Invalid or expired token"
    ACCESS_DENIED = "Access denied"
    EMAIL_SEND_FAILED = "Failed to send email"
    OAUTH_FAILED = "OAuth authentication failed"
    SERVER_ERROR = "Internal server error"
    INVALID_OTP = "Invalid or expired OTP"


class PaginationParams(BaseModel):
    """Schema for pagination parameters"""

    page: int = Field(default=1, ge=1, description="Page number (1-indexed)")
    limit: int = Field(default=20, ge=1, le=100, description="Items per page")

    @property
    def skip(self) -> int:
        """Calculate skip value for database queries"""
        return (self.page - 1) * self.limit


class HealthCheckResponse(BaseModel):
    """Schema for health check endpoint response"""

    status: Literal["healthy", "unhealthy"]
    timestamp: str
    service: str
    version: str
    database: Literal["connected", "disconnected"]


class FileInfo(BaseModel):
    """Schema for file information"""

    filename: str
    size: int
    content_type: str
    upload_timestamp: str


class ErrorDetail(BaseModel):
    """Schema for detailed error information"""

    field: Optional[str] = None
    message: str
    code: Optional[str] = None

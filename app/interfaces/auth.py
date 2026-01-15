"""
Authentication Interfaces and Schemas

Type-safe Pydantic schemas for authentication-related operations.
No 'Any' or 'Unknown' types - all fields are explicitly typed.
"""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


# ====================================================================
# REQUEST SCHEMAS
# ====================================================================


class SignupRequest(BaseModel):
    """Schema for user signup/registration request"""

    name: str = Field(..., min_length=2, max_length=100, description="User's full name")
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., min_length=6, max_length=100, description="User's password")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Validate name is not empty and contains valid characters"""
        if not v.strip():
            raise ValueError("Name cannot be empty")
        return v.strip()

    model_config = {"str_strip_whitespace": True}


class LoginRequest(BaseModel):
    """Schema for user login request"""

    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., min_length=1, description="User's password")


class ForgotPasswordRequest(BaseModel):
    """Schema for forgot password request"""

    email: EmailStr = Field(..., description="User's email address")


class ResetPasswordRequest(BaseModel):
    """Schema for password reset with OTP"""

    email: EmailStr = Field(..., description="User's email address")
    otp: str = Field(..., min_length=6, max_length=6, description="6-digit OTP code")
    newPassword: str = Field(..., min_length=6, max_length=100, alias="newPassword")

    @field_validator("otp")
    @classmethod
    def validate_otp(cls, v: str) -> str:
        """Validate OTP is numeric"""
        if not v.isdigit():
            raise ValueError("OTP must contain only digits")
        return v


class GoogleOAuthRequest(BaseModel):
    """Schema for Google OAuth token verification"""

    googleToken: str = Field(..., min_length=1, alias="googleToken")


# ====================================================================
# RESPONSE SCHEMAS
# ====================================================================


class UserResponse(BaseModel):
    """Schema for user data in responses (without sensitive data)"""

    id: int
    name: str
    email: str
    provider: Optional[str] = None
    profilePicture: Optional[str] = Field(None, alias="profilePicture")
    emailVerified: bool = Field(default=False, alias="emailVerified")
    createdAt: datetime = Field(..., alias="createdAt")
    updatedAt: datetime = Field(..., alias="updatedAt")
    passwordUpdatedAt: Optional[datetime] = Field(None, alias="passwordUpdatedAt")

    model_config = {
        "from_attributes": True,
        "populate_by_name": True,
    }


class AuthResponse(BaseModel):
    """Schema for authentication response with user and token"""

    user: UserResponse
    token: str


class ApiResponse(BaseModel):
    """Generic API response schema"""

    success: bool
    message: str
    data: Optional[dict[str, str | int | bool | list[str] | None]] = None
    error: Optional[str] = None


class PaginatedUsersResponse(BaseModel):
    """Schema for paginated users list response"""

    items: list[UserResponse]
    total: int
    page: int
    limit: int
    hasMore: bool = Field(..., alias="hasMore")

    model_config = {"populate_by_name": True}


class OAuthStatusResponse(BaseModel):
    """Schema for OAuth configuration status"""

    googleOAuthConfigured: bool = Field(..., alias="googleOAuthConfigured")
    callbackUrl: str = Field(..., alias="callbackUrl")
    frontendUrl: str = Field(..., alias="frontendUrl")

    model_config = {"populate_by_name": True}


# ====================================================================
# INTERNAL DATA TRANSFER OBJECTS
# ====================================================================


class CreateUserData(BaseModel):
    """Internal DTO for creating a new user"""

    name: str
    email: str
    password: Optional[str] = None
    googleId: Optional[str] = Field(None, alias="googleId")
    provider: Literal["local", "google"] = "local"
    profilePicture: Optional[str] = Field(None, alias="profilePicture")
    emailVerified: bool = Field(default=False, alias="emailVerified")

    model_config = {"populate_by_name": True}


class UpdateUserData(BaseModel):
    """Internal DTO for updating user data"""

    name: Optional[str] = None
    profilePicture: Optional[str] = Field(None, alias="profilePicture")
    emailVerified: Optional[bool] = Field(None, alias="emailVerified")

    model_config = {"populate_by_name": True}


class JWTPayload(BaseModel):
    """Schema for JWT token payload"""

    userId: int = Field(..., alias="userId")
    email: str
    provider: str = "local"
    exp: Optional[int] = None
    iat: Optional[int] = None

    model_config = {"populate_by_name": True}


class OTPVerificationResult(BaseModel):
    """Schema for OTP verification result"""

    valid: bool
    message: str


class GoogleProfileData(BaseModel):
    """Schema for Google OAuth profile data"""

    id: str
    email: str
    name: str
    picture: Optional[str] = None
    verified_email: bool = Field(default=True, alias="verified_email")

    model_config = {"populate_by_name": True}

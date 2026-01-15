"""
Application Configuration

This module handles all configuration settings using Pydantic Settings.
Settings are loaded from environment variables and .env file.
"""

from typing import List
from pydantic import Field, PostgresDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with validation and type safety"""

    # Application
    APP_NAME: str = Field(default="FastAPI Authentication Backend")
    ENVIRONMENT: str = Field(default="development")
    DEBUG: bool = Field(default=True)
    HOST: str = Field(default="0.0.0.0")
    PORT: int = Field(default=5000)
    API_V1_PREFIX: str = Field(default="/api")

    # Database
    DATABASE_URL: PostgresDsn
    DB_POOL_SIZE: int = Field(default=5)
    DB_MAX_OVERFLOW: int = Field(default=10)
    DB_POOL_TIMEOUT: int = Field(default=30)
    DB_POOL_RECYCLE: int = Field(default=3600)

    # JWT
    JWT_SECRET: str
    JWT_ALGORITHM: str = Field(default="HS256")
    JWT_EXPIRES_IN_HOURS: int = Field(default=24)
    REFRESH_TOKEN_EXPIRES_IN_DAYS: int = Field(default=7)

    # Security
    CORS_ORIGINS: str = Field(default="http://localhost:3000")
    PASSWORD_BCRYPT_ROUNDS: int = Field(default=10)
    SESSION_SECRET: str

    # Email Configuration
    EMAIL_HOST: str = Field(default="smtp.gmail.com")
    EMAIL_PORT: int = Field(default=587)
    EMAIL_USER: str
    EMAIL_PASSWORD: str
    EMAIL_FROM_NAME: str = Field(default="Basic Auth System")
    EMAIL_USE_TLS: bool = Field(default=True)

    # Google OAuth
    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str
    GOOGLE_PROJECT_ID: str = Field(default="")
    GOOGLE_CALLBACK_URL: str

    # Frontend
    FRONTEND_URL: str = Field(default="http://localhost:3000")

    # OTP Configuration
    OTP_EXPIRATION_MINUTES: int = Field(default=10)
    OTP_LENGTH: int = Field(default=6)

    # Admin
    ADMIN_EMAILS: str = Field(default="")

    # Gemini AI
    GEMINI_API_KEY: str = Field(default="")

    # Logging
    LOG_LEVEL: str = Field(default="INFO")
    LOG_FILE: str = Field(default="logs/app.log")

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = Field(default=100)

    # File Upload
    MAX_FILE_SIZE_MB: int = Field(default=10)
    ALLOWED_EXTENSIONS: str = Field(default=".txt,.pdf,.doc,.docx,.jpg,.jpeg,.png,.gif")
    UPLOAD_DIR: str = Field(default="uploads")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @field_validator("CORS_ORIGINS")
    @classmethod
    def assemble_cors_origins(cls, v: str) -> List[str]:
        """Parse CORS origins from comma-separated string"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @field_validator("ADMIN_EMAILS")
    @classmethod
    def parse_admin_emails(cls, v: str) -> List[str]:
        """Parse admin emails from comma-separated string"""
        if isinstance(v, str) and v:
            return [email.strip().lower() for email in v.split(",")]
        return []

    @field_validator("ALLOWED_EXTENSIONS")
    @classmethod
    def parse_allowed_extensions(cls, v: str) -> List[str]:
        """Parse allowed file extensions from comma-separated string"""
        if isinstance(v, str):
            return [ext.strip().lower() for ext in v.split(",")]
        return v

    @property
    def cors_origins_list(self) -> List[str]:
        """Get CORS origins as a list"""
        if isinstance(self.CORS_ORIGINS, list):
            return self.CORS_ORIGINS
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    @property
    def admin_emails_list(self) -> List[str]:
        """Get admin emails as a list"""
        if isinstance(self.ADMIN_EMAILS, list):
            return self.ADMIN_EMAILS
        return [email.strip().lower() for email in self.ADMIN_EMAILS.split(",")]


# Create a global settings instance
settings = Settings()

"""
User Database Model

This model represents the users table in PostgreSQL database.
It matches the Prisma schema from the Node.js backend.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class User(Base):
    """
    User model representing the users table.

    This model is compatible with the existing PostgreSQL database
    created by the Node.js backend using Prisma.
    """

    __tablename__ = "users"

    # Primary Key
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Basic Information
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Timestamps
    createdAt: Mapped[datetime] = mapped_column(
        "createdAt",
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updatedAt: Mapped[datetime] = mapped_column(
        "updatedAt",
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Password Reset Fields
    resetOTP: Mapped[Optional[str]] = mapped_column("resetOTP", String(6), nullable=True)
    otpCreatedAt: Mapped[Optional[datetime]] = mapped_column(
        "otpCreatedAt",
        DateTime(timezone=True),
        nullable=True,
    )
    otpExpiresAt: Mapped[Optional[datetime]] = mapped_column(
        "otpExpiresAt",
        DateTime(timezone=True),
        nullable=True,
    )
    passwordUpdatedAt: Mapped[Optional[datetime]] = mapped_column(
        "passwordUpdatedAt",
        DateTime(timezone=True),
        nullable=True,
    )

    # OAuth Fields
    googleId: Mapped[Optional[str]] = mapped_column(
        "googleId",
        String(100),
        unique=True,
        nullable=True,
        index=True,
    )
    provider: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    profilePicture: Mapped[Optional[str]] = mapped_column(
        "profilePicture",
        String(500),
        nullable=True,
    )
    emailVerified: Mapped[bool] = mapped_column(
        "emailVerified",
        Boolean,
        default=False,
        nullable=False,
    )

    def __repr__(self) -> str:
        """String representation of User"""
        return f"<User(id={self.id}, email='{self.email}', name='{self.name}')>"

    def to_dict(self) -> dict[str, str | int | bool | datetime | None]:
        """Convert user to dictionary (without password)"""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "provider": self.provider,
            "profilePicture": self.profilePicture,
            "emailVerified": self.emailVerified,
            "createdAt": self.createdAt,
            "updatedAt": self.updatedAt,
            "passwordUpdatedAt": self.passwordUpdatedAt,
        }

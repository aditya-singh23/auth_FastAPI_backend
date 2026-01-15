"""
Authentication Repository

Data access layer for user-related database operations.
Follows the repository pattern for separation of concerns.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.interfaces.auth import CreateUserData, OTPVerificationResult, UpdateUserData
from app.models.user import User
from app.utils.decorators import log_execution_time

logger = logging.getLogger(__name__)


class UserRepository:
    """Repository for user database operations"""

    def __init__(self, db: AsyncSession):
        """
        Initialize repository with database session.

        Args:
            db: SQLAlchemy async session
        """
        self.db = db

    @log_execution_time
    async def create_user(self, user_data: CreateUserData) -> User:
        """
        Create a new user in the database.

        Args:
            user_data: User creation data

        Returns:
            User: Created user model

        Raises:
            Exception: If user creation fails
        """
        user = User(
            name=user_data.name,
            email=user_data.email.lower(),
            password=user_data.password,
            googleId=user_data.googleId,
            provider=user_data.provider,
            profilePicture=user_data.profilePicture,
            emailVerified=user_data.emailVerified,
        )

        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)

        logger.info(f"Created user: {user.email}")
        return user

    @log_execution_time
    async def find_by_email(self, email: str) -> Optional[User]:
        """
        Find user by email address.

        Args:
            email: User's email address

        Returns:
            Optional[User]: User if found, None otherwise
        """
        result = await self.db.execute(select(User).where(User.email == email.lower()))
        return result.scalar_one_or_none()

    @log_execution_time
    async def find_by_id(self, user_id: int) -> Optional[User]:
        """
        Find user by ID.

        Args:
            user_id: User's ID

        Returns:
            Optional[User]: User if found, None otherwise
        """
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    @log_execution_time
    async def find_by_google_id(self, google_id: str) -> Optional[User]:
        """
        Find user by Google ID.

        Args:
            google_id: Google OAuth ID

        Returns:
            Optional[User]: User if found, None otherwise
        """
        result = await self.db.execute(select(User).where(User.googleId == google_id))
        return result.scalar_one_or_none()

    @log_execution_time
    async def get_all_paginated(self, skip: int, limit: int) -> list[User]:
        """
        Get paginated list of users.

        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            list[User]: List of users
        """
        result = await self.db.execute(
            select(User).order_by(User.createdAt.desc()).offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    @log_execution_time
    async def count_users(self) -> int:
        """
        Get total count of users.

        Returns:
            int: Total number of users
        """
        from sqlalchemy import func

        result = await self.db.execute(select(func.count(User.id)))
        count = result.scalar_one()
        return count if count is not None else 0

    @log_execution_time
    async def update_password(self, email: str, hashed_password: str) -> Optional[User]:
        """
        Update user's password.

        Args:
            email: User's email
            hashed_password: New hashed password

        Returns:
            Optional[User]: Updated user or None if not found
        """
        user = await self.find_by_email(email)
        if not user:
            logger.warning(f"User not found for password update: {email}")
            return None

        user.password = hashed_password
        user.passwordUpdatedAt = datetime.utcnow()

        await self.db.flush()
        await self.db.refresh(user)

        logger.info(f"Updated password for user: {email}")
        return user

    @log_execution_time
    async def store_otp(self, email: str, otp: str) -> bool:
        """
        Store OTP for password reset.

        Args:
            email: User's email
            otp: Generated OTP code

        Returns:
            bool: True if successful, False otherwise
        """
        user = await self.find_by_email(email)
        if not user:
            logger.warning(f"User not found for OTP storage: {email}")
            return False

        expiration_time = datetime.utcnow() + timedelta(minutes=settings.OTP_EXPIRATION_MINUTES)

        user.resetOTP = otp
        user.otpCreatedAt = datetime.utcnow()
        user.otpExpiresAt = expiration_time

        await self.db.flush()

        logger.info(f"Stored OTP for user: {email}")
        return True

    @log_execution_time
    async def verify_otp(self, email: str, otp: str) -> OTPVerificationResult:
        """
        Verify OTP for password reset.

        Args:
            email: User's email
            otp: OTP code to verify

        Returns:
            OTPVerificationResult: Verification result with status and message
        """
        user = await self.find_by_email(email)
        if not user:
            logger.warning(f"User not found for OTP verification: {email}")
            return OTPVerificationResult(valid=False, message="User not found")

        if not user.resetOTP:
            logger.warning(f"No OTP found for user: {email}")
            return OTPVerificationResult(valid=False, message="No OTP found. Please request a new one.")

        if not user.otpExpiresAt or datetime.utcnow() > user.otpExpiresAt:
            logger.warning(f"Expired OTP for user: {email}")
            return OTPVerificationResult(valid=False, message="OTP has expired. Please request a new one.")

        if user.resetOTP != otp:
            logger.warning(f"Invalid OTP for user: {email}")
            return OTPVerificationResult(valid=False, message="Invalid OTP code. Please check and try again.")

        logger.info(f"OTP verified successfully for user: {email}")
        return OTPVerificationResult(valid=True, message="OTP verified successfully")

    @log_execution_time
    async def clear_otp(self, email: str) -> bool:
        """
        Clear OTP data after successful password reset.

        Args:
            email: User's email

        Returns:
            bool: True if successful, False otherwise
        """
        user = await self.find_by_email(email)
        if not user:
            logger.warning(f"User not found for OTP clearing: {email}")
            return False

        user.resetOTP = None
        user.otpCreatedAt = None
        user.otpExpiresAt = None

        await self.db.flush()

        logger.info(f"Cleared OTP for user: {email}")
        return True

    @log_execution_time
    async def update_profile(self, user_id: int, update_data: UpdateUserData) -> Optional[User]:
        """
        Update user profile information.

        Args:
            user_id: User's ID
            update_data: Data to update

        Returns:
            Optional[User]: Updated user or None if not found
        """
        user = await self.find_by_id(user_id)
        if not user:
            logger.warning(f"User not found for profile update: {user_id}")
            return None

        if update_data.name is not None:
            user.name = update_data.name
        if update_data.profilePicture is not None:
            user.profilePicture = update_data.profilePicture
        if update_data.emailVerified is not None:
            user.emailVerified = update_data.emailVerified

        user.updatedAt = datetime.utcnow()

        await self.db.flush()
        await self.db.refresh(user)

        logger.info(f"Updated profile for user: {user_id}")
        return user

    @log_execution_time
    async def delete_user(self, user_id: int) -> bool:
        """
        Delete a user from the database.

        Args:
            user_id: User's ID

        Returns:
            bool: True if deleted, False if not found
        """
        user = await self.find_by_id(user_id)
        if not user:
            logger.warning(f"User not found for deletion: {user_id}")
            return False

        await self.db.delete(user)
        await self.db.flush()

        logger.info(f"Deleted user: {user_id}")
        return True

    @log_execution_time
    async def email_exists(self, email: str) -> bool:
        """
        Check if email already exists.

        Args:
            email: Email to check

        Returns:
            bool: True if email exists, False otherwise
        """
        user = await self.find_by_email(email)
        return user is not None

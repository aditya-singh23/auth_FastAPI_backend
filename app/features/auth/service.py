"""
Authentication Service

Business logic layer for authentication operations.
Handles user registration, login, password reset, and OAuth.
"""

import logging
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.features.auth.repository import UserRepository
from app.interfaces.auth import (
    AuthResponse,
    CreateUserData,
    ForgotPasswordRequest,
    LoginRequest,
    ResetPasswordRequest,
    SignupRequest,
    UserResponse,
)
from app.interfaces.common import ResponseMessage
from app.utils.decorators import log_execution_time
from app.utils.email import send_otp_email

logger = logging.getLogger(__name__)


class AuthService:
    """Service for authentication business logic"""

    def __init__(self, db: AsyncSession):
        """
        Initialize service with database session.

        Args:
            db: SQLAlchemy async session
        """
        self.db = db
        self.repository = UserRepository(db)

    @log_execution_time
    async def register(self, signup_data: SignupRequest) -> tuple[bool, str, Optional[AuthResponse]]:
        """
        Register a new user.

        Args:
            signup_data: User signup data

        Returns:
            tuple: (success, message, auth_response)
        """
        # Check if user already exists
        existing_user = await self.repository.find_by_email(signup_data.email)
        if existing_user:
            logger.warning(f"Registration attempt for existing email: {signup_data.email}")
            return False, ResponseMessage.USER_EXISTS.value, None

        # Hash password
        hashed_password = hash_password(signup_data.password)

        # Create user data
        user_data = CreateUserData(
            name=signup_data.name,
            email=signup_data.email,
            password=hashed_password,
            provider="local",
            emailVerified=False,
        )

        # Create user
        user = await self.repository.create_user(user_data)

        # Generate JWT token
        token = create_access_token(
            data={"userId": user.id, "email": user.email, "provider": "local"}
        )

        # Create response
        user_response = UserResponse.model_validate(user)
        auth_response = AuthResponse(user=user_response, token=token)

        logger.info(f"User registered successfully: {user.email}")
        return True, ResponseMessage.USER_CREATED.value, auth_response

    @log_execution_time
    async def login(self, login_data: LoginRequest) -> tuple[bool, str, Optional[AuthResponse]]:
        """
        Authenticate user login.

        Args:
            login_data: User login credentials

        Returns:
            tuple: (success, message, auth_response)
        """
        # Find user by email
        user = await self.repository.find_by_email(login_data.email)
        if not user:
            logger.warning(f"Login attempt for non-existent user: {login_data.email}")
            return False, ResponseMessage.INVALID_CREDENTIALS.value, None

        # Check if user has a password (OAuth users might not)
        if not user.password:
            logger.warning(f"Login attempt for OAuth user without password: {login_data.email}")
            return False, "Please sign in using Google OAuth", None

        # Verify password
        if not verify_password(login_data.password, user.password):
            logger.warning(f"Invalid password for user: {login_data.email}")
            return False, ResponseMessage.INVALID_CREDENTIALS.value, None

        # Generate JWT token
        token = create_access_token(
            data={
                "userId": user.id,
                "email": user.email,
                "provider": user.provider or "local",
            }
        )

        # Create response
        user_response = UserResponse.model_validate(user)
        auth_response = AuthResponse(user=user_response, token=token)

        logger.info(f"User logged in successfully: {user.email}")
        return True, ResponseMessage.LOGIN_SUCCESS.value, auth_response

    @log_execution_time
    async def forgot_password(self, request_data: ForgotPasswordRequest) -> tuple[bool, str]:
        """
        Handle forgot password request - send OTP via email.

        Args:
            request_data: Forgot password request data

        Returns:
            tuple: (success, message)
        """
        # Find user by email
        user = await self.repository.find_by_email(request_data.email)

        # For security, always return success message even if user doesn't exist
        if not user:
            logger.warning(f"Forgot password request for non-existent user: {request_data.email}")
            return True, ResponseMessage.OTP_SENT.value

        # Send OTP email
        success, otp, error = await send_otp_email(user.email, user.name)

        if not success or not otp:
            logger.error(f"Failed to send OTP email: {error}")
            return False, ResponseMessage.EMAIL_SEND_FAILED.value

        # Store OTP in database
        otp_stored = await self.repository.store_otp(user.email, otp)
        if not otp_stored:
            logger.error(f"Failed to store OTP for user: {user.email}")
            return False, "Failed to process password reset request"

        logger.info(f"OTP sent successfully to: {user.email}")
        return True, ResponseMessage.OTP_SENT.value

    @log_execution_time
    async def reset_password(
        self, reset_data: ResetPasswordRequest
    ) -> tuple[bool, str, Optional[AuthResponse]]:
        """
        Reset password with OTP verification.

        Args:
            reset_data: Password reset data with OTP

        Returns:
            tuple: (success, message, auth_response)
        """
        # Verify OTP
        otp_result = await self.repository.verify_otp(reset_data.email, reset_data.otp)
        if not otp_result.valid:
            logger.warning(f"Invalid OTP for password reset: {reset_data.email}")
            return False, otp_result.message, None

        # Hash new password
        hashed_password = hash_password(reset_data.newPassword)

        # Update password
        user = await self.repository.update_password(reset_data.email, hashed_password)
        if not user:
            logger.error(f"Failed to update password for user: {reset_data.email}")
            return False, "Failed to update password", None

        # Clear OTP
        await self.repository.clear_otp(reset_data.email)

        # Generate new JWT token
        token = create_access_token(
            data={
                "userId": user.id,
                "email": user.email,
                "provider": user.provider or "local",
            }
        )

        # Create response
        user_response = UserResponse.model_validate(user)
        auth_response = AuthResponse(user=user_response, token=token)

        logger.info(f"Password reset successfully for user: {user.email}")
        return True, ResponseMessage.PASSWORD_RESET_SUCCESS.value, auth_response

    @log_execution_time
    async def get_users_paginated(
        self, page: int, limit: int
    ) -> tuple[list[UserResponse], int, bool]:
        """
        Get paginated list of users.

        Args:
            page: Page number (1-indexed)
            limit: Items per page

        Returns:
            tuple: (users, total_count, has_more)
        """
        skip = (page - 1) * limit

        # Get users and total count
        users = await self.repository.get_all_paginated(skip, limit)
        total = await self.repository.count_users()

        # Convert to response models
        user_responses = [UserResponse.model_validate(user) for user in users]

        # Calculate if there are more users
        has_more = skip + len(users) < total

        logger.info(f"Retrieved {len(users)} users (page {page}, total {total})")
        return user_responses, total, has_more

    @log_execution_time
    async def find_or_create_google_user(
        self, google_id: str, email: str, name: str, picture: Optional[str] = None
    ) -> Optional[AuthResponse]:
        """
        Find existing user by Google ID or create new user from Google OAuth.

        Args:
            google_id: Google OAuth ID
            email: User's email from Google
            name: User's name from Google
            picture: User's profile picture URL from Google

        Returns:
            Optional[AuthResponse]: Auth response with user and token
        """
        # Try to find by Google ID first
        user = await self.repository.find_by_google_id(google_id)

        if not user:
            # Try to find by email
            user = await self.repository.find_by_email(email)

            if user:
                # Update existing user with Google ID
                user.googleId = google_id
                user.provider = "google"
                user.emailVerified = True
                if picture:
                    user.profilePicture = picture
                await self.db.flush()
                await self.db.refresh(user)
                logger.info(f"Updated existing user with Google OAuth: {email}")
            else:
                # Create new user
                user_data = CreateUserData(
                    name=name,
                    email=email,
                    googleId=google_id,
                    provider="google",
                    profilePicture=picture,
                    emailVerified=True,
                )
                user = await self.repository.create_user(user_data)
                logger.info(f"Created new user from Google OAuth: {email}")

        # Generate JWT token
        token = create_access_token(
            data={"userId": user.id, "email": user.email, "provider": "google"}
        )

        # Create response
        user_response = UserResponse.model_validate(user)
        return AuthResponse(user=user_response, token=token)

    @log_execution_time
    async def check_email_exists(self, email: str) -> bool:
        """
        Check if email already exists.

        Args:
            email: Email to check

        Returns:
            bool: True if email exists
        """
        return await self.repository.email_exists(email)

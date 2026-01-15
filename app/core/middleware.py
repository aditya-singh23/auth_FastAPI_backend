"""
Authentication Middleware

Middleware for JWT token verification and user authentication.
"""

import logging
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.interfaces.auth import JWTPayload, UserResponse
from app.interfaces.common import ResponseMessage
from app.models.user import User

logger = logging.getLogger(__name__)

# HTTP Bearer scheme for token extraction
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Dependency to get current authenticated user from JWT token.

    Args:
        credentials: HTTP Authorization credentials
        db: Database session

    Returns:
        User: Current authenticated user

    Raises:
        HTTPException: If token is invalid or user not found
    """
    token = credentials.credentials

    # Decode and validate token
    payload = decode_access_token(token)
    if not payload:
        logger.warning("Invalid or expired token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ResponseMessage.INVALID_TOKEN.value,
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Extract user ID from payload
    user_id = payload.get("userId")
    if not user_id:
        logger.warning("Token missing userId")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ResponseMessage.INVALID_TOKEN.value,
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Fetch user from database
    from sqlalchemy import select

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        logger.warning(f"User not found for ID: {user_id}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=ResponseMessage.USER_NOT_FOUND.value,
            headers={"WWW-Authenticate": "Bearer"},
        )

    logger.info(f"Authenticated user: {user.email}")
    return user


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """
    Optional authentication - returns user if token is valid, None otherwise.

    Args:
        credentials: Optional HTTP Authorization credentials
        db: Database session

    Returns:
        Optional[User]: User if authenticated, None otherwise
    """
    if not credentials:
        return None

    try:
        return await get_current_user(credentials, db)
    except HTTPException:
        return None


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """
    Dependency to require admin access.

    Args:
        current_user: Current authenticated user

    Returns:
        User: Current user if admin

    Raises:
        HTTPException: If user is not an admin
    """
    admin_emails = settings.admin_emails_list

    if not admin_emails or current_user.email.lower() not in admin_emails:
        logger.warning(f"Non-admin user attempted admin access: {current_user.email}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=ResponseMessage.ACCESS_DENIED.value,
        )

    logger.info(f"Admin access granted: {current_user.email}")
    return current_user


def get_user_response(user: User) -> UserResponse:
    """
    Convert User model to UserResponse.

    Args:
        user: User model

    Returns:
        UserResponse: User response schema
    """
    return UserResponse.model_validate(user)

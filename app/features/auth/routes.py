"""
Authentication Routes

FastAPI routes for authentication endpoints.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from google.auth.transport import requests
from google.oauth2 import id_token
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.middleware import get_current_user, require_admin
from app.features.auth.service import AuthService
from app.interfaces.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    GoogleOAuthRequest,
    LoginRequest,
    OAuthStatusResponse,
    PaginatedUsersResponse,
    ResetPasswordRequest,
    SignupRequest,
    UserResponse,
)
from app.interfaces.common import HTTPStatus, PaginationParams, ResponseMessage
from app.models.user import User
from app.utils.decorators import log_execution_time

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


# ====================================================================
# BASIC AUTH ROUTES
# ====================================================================


@router.post(
    "/signup",
    response_model=dict[str, bool | str | AuthResponse],
    status_code=status.HTTP_201_CREATED,
)
@log_execution_time
async def signup(
    signup_data: SignupRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool | str | AuthResponse]:
    """
    Register a new user.

    Args:
        signup_data: User signup data
        db: Database session

    Returns:
        dict: Response with success status, message, and auth data
    """
    service = AuthService(db)
    success, message, auth_response = await service.register(signup_data)

    if not success or not auth_response:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message,
        )

    await db.commit()

    return {
        "success": True,
        "message": message,
        "data": auth_response,
    }


@router.post("/login", response_model=dict[str, bool | str | AuthResponse])
@log_execution_time
async def login(
    login_data: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool | str | AuthResponse]:
    """
    Authenticate user and return JWT token.

    Args:
        login_data: User login credentials
        db: Database session

    Returns:
        dict: Response with success status, message, and auth data
    """
    service = AuthService(db)
    success, message, auth_response = await service.login(login_data)

    if not success or not auth_response:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=message,
        )

    await db.commit()

    return {
        "success": True,
        "message": message,
        "data": auth_response,
    }


@router.post("/forgot-password", response_model=dict[str, bool | str])
@log_execution_time
async def forgot_password(
    request_data: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool | str]:
    """
    Request password reset OTP via email.

    Args:
        request_data: Forgot password request data
        background_tasks: FastAPI background tasks
        db: Database session

    Returns:
        dict: Response with success status and message
    """
    service = AuthService(db)
    success, message = await service.forgot_password(request_data)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=message,
        )

    await db.commit()

    return {
        "success": True,
        "message": message,
    }


@router.post("/reset-password", response_model=dict[str, bool | str | AuthResponse])
@log_execution_time
async def reset_password(
    reset_data: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool | str | AuthResponse]:
    """
    Reset password with OTP verification.

    Args:
        reset_data: Password reset data with OTP
        db: Database session

    Returns:
        dict: Response with success status, message, and auth data
    """
    service = AuthService(db)
    success, message, auth_response = await service.reset_password(reset_data)

    if not success or not auth_response:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message,
        )

    await db.commit()

    return {
        "success": True,
        "message": message,
        "data": auth_response,
    }


@router.get("/profile", response_model=dict[str, bool | str | UserResponse])
@log_execution_time
async def get_profile(
    current_user: User = Depends(get_current_user),
) -> dict[str, bool | str | UserResponse]:
    """
    Get current user profile (requires authentication).

    Args:
        current_user: Current authenticated user

    Returns:
        dict: Response with user profile data
    """
    user_response = UserResponse.model_validate(current_user)

    return {
        "success": True,
        "message": ResponseMessage.PROFILE_RETRIEVED.value,
        "data": {"user": user_response},
    }


@router.get("/users", response_model=dict[str, bool | str | PaginatedUsersResponse])
@log_execution_time
async def get_users(
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool | str | PaginatedUsersResponse]:
    """
    Get paginated list of users (requires authentication).

    Args:
        page: Page number (1-indexed)
        limit: Items per page
        current_user: Current authenticated user
        db: Database session

    Returns:
        dict: Response with paginated users list
    """
    service = AuthService(db)
    users, total, has_more = await service.get_users_paginated(page, limit)

    paginated_response = PaginatedUsersResponse(
        items=users,
        total=total,
        page=page,
        limit=limit,
        hasMore=has_more,
    )

    return {
        "success": True,
        "message": ResponseMessage.USERS_RETRIEVED.value,
        "data": paginated_response,
    }


@router.get("/check-email", response_model=dict[str, bool | str | dict[str, bool]])
@log_execution_time
async def check_email(
    email: str = Query(..., description="Email to check"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool | str | dict[str, bool]]:
    """
    Check if email already exists.

    Args:
        email: Email to check
        db: Database session

    Returns:
        dict: Response with exists status
    """
    service = AuthService(db)
    exists = await service.check_email_exists(email)

    return {
        "success": True,
        "message": "Email check completed",
        "data": {"exists": exists},
    }


@router.get("/health", response_model=dict[str, bool | str | dict[str, str]])
@log_execution_time
async def health_check() -> dict[str, bool | str | dict[str, str]]:
    """
    Health check endpoint for authentication service.

    Returns:
        dict: Health status response
    """
    from datetime import datetime

    return {
        "success": True,
        "message": "Auth service is healthy",
        "data": {
            "timestamp": datetime.utcnow().isoformat(),
            "service": "auth",
            "status": "operational",
        },
    }


# ====================================================================
# GOOGLE OAUTH ROUTES
# ====================================================================


@router.get("/google")
@log_execution_time
async def google_oauth_login() -> dict[str, str]:
    """
    Initiate Google OAuth login flow - redirects to Google.

    Returns:
        dict: Redirect URL to Google OAuth
    """
    from urllib.parse import urlencode

    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth is not configured on the server",
        )

    # Build Google OAuth URL
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_CALLBACK_URL,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "consent",
    }

    google_auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"

    logger.info("Initiating Google OAuth flow")
    
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url=google_auth_url)


@router.get("/google/callback")
@log_execution_time
async def google_oauth_callback(
    code: str = Query(..., description="Authorization code from Google"),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """
    Handle Google OAuth callback - exchange code for tokens.

    Args:
        code: Authorization code from Google
        db: Database session

    Returns:
        dict: Redirect to frontend with token
    """
    try:
        import httpx

        # Exchange authorization code for tokens
        token_url = "https://oauth2.googleapis.com/token"
        token_data = {
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": settings.GOOGLE_CALLBACK_URL,
            "grant_type": "authorization_code",
        }

        async with httpx.AsyncClient() as client:
            token_response = await client.post(token_url, data=token_data)
            token_response.raise_for_status()
            tokens = token_response.json()

        # Get user info from Google
        access_token = tokens.get("access_token")
        if not access_token:
            raise ValueError("No access token received from Google")

        async with httpx.AsyncClient() as client:
            user_info_response = await client.get(
                "https://www.googleapis.com/oauth2/v2/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            user_info_response.raise_for_status()
            user_info = user_info_response.json()

        # Extract user data
        google_id = user_info.get("id")
        email = user_info.get("email")
        name = user_info.get("name")
        picture = user_info.get("picture")

        if not google_id or not email or not name:
            raise ValueError("Missing required user information from Google")

        # Find or create user
        service = AuthService(db)
        auth_response = await service.find_or_create_google_user(
            google_id=google_id,
            email=email,
            name=name,
            picture=picture,
        )

        if not auth_response:
            raise ValueError("Failed to create or find user")

        await db.commit()

        # Redirect to frontend with token and user data
        import json
        from urllib.parse import urlencode, quote
        from fastapi.responses import RedirectResponse

        # Serialize user data to JSON
        user_dict = auth_response.user.model_dump(mode="json")
        user_json = json.dumps(user_dict)

        redirect_params = {
            "token": auth_response.token,
            "user": user_json,
        }
        redirect_url = f"{settings.FRONTEND_URL}/oauth/callback?{urlencode(redirect_params)}"

        logger.info(f"Google OAuth successful for user: {email}")
        return RedirectResponse(url=redirect_url)

    except httpx.HTTPStatusError as e:
        logger.error(f"Google OAuth HTTP error: {str(e)}", exc_info=True)
        from fastapi.responses import RedirectResponse

        error_url = f"{settings.FRONTEND_URL}/login?error=oauth_failed"
        return RedirectResponse(url=error_url)
    except Exception as e:
        logger.error(f"Google OAuth callback error: {str(e)}", exc_info=True)
        from fastapi.responses import RedirectResponse

        error_url = f"{settings.FRONTEND_URL}/login?error=oauth_failed"
        return RedirectResponse(url=error_url)


@router.post("/google/success", response_model=dict[str, bool | str | AuthResponse])
@log_execution_time
async def google_oauth_success(
    oauth_data: GoogleOAuthRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool | str | AuthResponse]:
    """
    Handle Google OAuth success via token verification.

    Args:
        oauth_data: Google OAuth token data
        db: Database session

    Returns:
        dict: Response with auth data
    """
    try:
        # Verify Google token
        id_info = id_token.verify_oauth2_token(
            oauth_data.googleToken,
            requests.Request(),
            settings.GOOGLE_CLIENT_ID,
        )

        # Extract user info
        google_id = id_info.get("sub")
        email = id_info.get("email")
        name = id_info.get("name")
        picture = id_info.get("picture")

        if not google_id or not email or not name:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing required Google profile information",
            )

        # Find or create user
        service = AuthService(db)
        auth_response = await service.find_or_create_google_user(
            google_id=google_id,
            email=email,
            name=name,
            picture=picture,
        )

        if not auth_response:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create or find user",
            )

        await db.commit()

        return {
            "success": True,
            "message": ResponseMessage.OAUTH_SUCCESS.value,
            "data": auth_response,
        }

    except ValueError as e:
        logger.error(f"Google OAuth token verification failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ResponseMessage.OAUTH_FAILED.value,
        )
    except Exception as e:
        logger.error(f"Google OAuth error: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ResponseMessage.OAUTH_FAILED.value,
        )


@router.get("/oauth/status", response_model=dict[str, bool | str | OAuthStatusResponse])
@log_execution_time
async def oauth_status() -> dict[str, bool | str | OAuthStatusResponse]:
    """
    Check OAuth configuration status.

    Returns:
        dict: OAuth configuration status
    """
    is_configured = bool(
        settings.GOOGLE_CLIENT_ID
        and settings.GOOGLE_CLIENT_SECRET
        and settings.GOOGLE_CALLBACK_URL
    )

    status_response = OAuthStatusResponse(
        googleOAuthConfigured=is_configured,
        callbackUrl=settings.GOOGLE_CALLBACK_URL,
        frontendUrl=settings.FRONTEND_URL,
    )

    return {
        "success": True,
        "message": "OAuth status retrieved",
        "data": status_response,
    }

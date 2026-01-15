"""
FastAPI Application Setup

Main application factory that creates and configures the FastAPI app.
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import close_db, init_db
from app.core.logging import logger
from app.features.auth.routes import router as auth_router
from app.features.documents.routes import router as document_router
from app.interfaces.common import HTTPStatus

# Import Socket.IO app
try:
    from app.socket import sio_app
    SOCKETIO_AVAILABLE = True
except ImportError:
    SOCKETIO_AVAILABLE = False
    logger.warning("Socket.IO not available - chat functionality disabled")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Lifespan context manager for startup and shutdown events.

    Args:
        app: FastAPI application instance

    Yields:
        None
    """
    # Startup
    logger.info(f"Starting {settings.APP_NAME}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    logger.info(f"Debug mode: {settings.DEBUG}")

    # Initialize database (only in development)
    if settings.ENVIRONMENT == "development":
        logger.info("Initializing database...")
        # Note: In production, use Alembic migrations instead
        # await init_db()

    logger.info("✅ Application startup complete")

    yield

    # Shutdown
    logger.info("Shutting down application...")
    await close_db()
    logger.info("✅ Application shutdown complete")


def create_app() -> FastAPI:
    """
    Create and configure FastAPI application.

    Returns:
        FastAPI: Configured application instance
    """
    app = FastAPI(
        title=settings.APP_NAME,
        description="FastAPI Authentication Backend with PostgreSQL",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include routers
    app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
    app.include_router(document_router, prefix=settings.API_V1_PREFIX)

    # Mount Socket.IO app if available
    if SOCKETIO_AVAILABLE:
        app.mount("/socket.io", sio_app)
        logger.info("✅ Socket.IO mounted at /socket.io")

    # Root endpoint
    @app.get("/")
    async def root() -> dict[str, str | dict[str, str]]:
        """Root endpoint - API status"""
        return {
            "success": True,
            "message": f"{settings.APP_NAME} is running!",
            "data": {
                "status": "OK",
                "version": "1.0.0",
                "environment": settings.ENVIRONMENT,
                "docs": "/docs",
            },
        }

    # API documentation endpoint
    @app.get(f"{settings.API_V1_PREFIX}")
    async def api_docs() -> dict[str, str | dict[str, dict[str, str]]]:
        """API documentation endpoint"""
        return {
            "success": True,
            "message": "API Documentation",
            "data": {
                "endpoints": {
                    "POST /api/auth/signup": "Create a new user account",
                    "POST /api/auth/login": "Authenticate user and get token",
                    "GET /api/auth/profile": "Get current user profile (protected)",
                    "GET /api/auth/users": "Get all users with pagination (protected)",
                    "POST /api/auth/forgot-password": "Request password reset OTP",
                    "POST /api/auth/reset-password": "Reset password with OTP",
                    "POST /api/auth/google/success": "Handle Google OAuth success",
                    "GET /api/auth/oauth/status": "Check OAuth configuration status",
                    "GET /api/auth/check-email": "Check if email exists",
                    "GET /api/auth/health": "Health check",
                },
            },
        }

    # Global exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc: Exception) -> JSONResponse:
        """Handle all unhandled exceptions"""
        logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)

        return JSONResponse(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "message": "Internal server error",
                "error": str(exc) if settings.DEBUG else "Something went wrong",
            },
        )

    logger.info("✅ FastAPI application created")
    return app


# Create app instance at module level for uvicorn
app = create_app()

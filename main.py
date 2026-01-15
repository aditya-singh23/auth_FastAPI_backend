"""
FastAPI Authentication Backend - Main Entry Point

This is the main entry point for the FastAPI application.
It initializes the app, configures middleware, and starts the server.
"""

import uvicorn
from app.main import create_app
from app.core.config import settings

# Create the FastAPI application instance
app = create_app()

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=True,
    )

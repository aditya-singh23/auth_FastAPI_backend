"""
Background Task Utilities

This module provides utilities for running tasks asynchronously in the background.
Replicates the async functionality from the Node.js backend.
"""

import asyncio
import logging
from typing import Callable, Optional

from fastapi import BackgroundTasks

logger = logging.getLogger(__name__)


async def cleanup_expired_otps() -> None:
    """
    Background task to clean up expired OTPs from database.

    This task runs periodically to remove expired OTP entries,
    keeping the database clean.
    """
    from datetime import datetime

    from sqlalchemy import delete, select
    from sqlalchemy.ext.asyncio import AsyncSession

    from app.core.database import AsyncSessionLocal
    from app.models.user import User

    logger.info("Starting cleanup of expired OTPs")

    try:
        async with AsyncSessionLocal() as session:
            # Find users with expired OTPs
            result = await session.execute(
                select(User).where(
                    User.otpExpiresAt.isnot(None),
                    User.otpExpiresAt < datetime.utcnow(),
                )
            )
            users_with_expired_otps = result.scalars().all()

            # Clear expired OTPs
            count = 0
            for user in users_with_expired_otps:
                user.resetOTP = None
                user.otpCreatedAt = None
                user.otpExpiresAt = None
                count += 1

            await session.commit()

            logger.info(f"Cleaned up {count} expired OTPs")

    except Exception as e:
        logger.error(f"Error cleaning up expired OTPs: {str(e)}", exc_info=True)


async def send_email_async(
    email: str,
    subject: str,
    content: str,
) -> None:
    """
    Send email asynchronously in the background.

    Args:
        email: Recipient email address
        subject: Email subject
        content: Email content
    """
    from app.utils.email import send_custom_email

    logger.info(f"Sending async email to {email}")

    try:
        success, error = await send_custom_email(email, subject, content)
        if success:
            logger.info(f"Successfully sent async email to {email}")
        else:
            logger.error(f"Failed to send async email to {email}: {error}")
    except Exception as e:
        logger.error(f"Error in async email sending: {str(e)}", exc_info=True)


def schedule_periodic_task(
    task_func: Callable[[], None],
    interval_seconds: int,
) -> asyncio.Task[None]:
    """
    Schedule a task to run periodically.

    Args:
        task_func: Async function to run periodically
        interval_seconds: Interval between runs in seconds

    Returns:
        asyncio.Task: The scheduled task
    """

    async def periodic_runner() -> None:
        """Run task periodically"""
        while True:
            try:
                await task_func()
            except Exception as e:
                logger.error(f"Error in periodic task {task_func.__name__}: {str(e)}", exc_info=True)
            await asyncio.sleep(interval_seconds)

    return asyncio.create_task(periodic_runner())


async def process_file_in_background(file_path: str) -> None:
    """
    Process a large file in the background.

    This demonstrates using the file generator utility for background processing.

    Args:
        file_path: Path to the file to process
    """
    from app.utils.generators import read_large_file_lines_async

    logger.info(f"Starting background file processing: {file_path}")

    try:
        line_count = 0
        async for line in read_large_file_lines_async(file_path):
            # Process each line
            line_count += 1
            # Add your processing logic here
            if line_count % 1000 == 0:
                logger.info(f"Processed {line_count} lines from {file_path}")

        logger.info(f"Completed background file processing: {file_path} ({line_count} lines)")

    except Exception as e:
        logger.error(f"Error processing file in background: {str(e)}", exc_info=True)


def add_background_task(
    background_tasks: BackgroundTasks,
    func: Callable[..., None],
    *args: str | int | bool,
    **kwargs: str | int | bool,
) -> None:
    """
    Add a task to FastAPI's background tasks.

    Args:
        background_tasks: FastAPI BackgroundTasks instance
        func: Function to run in background
        *args: Positional arguments for the function
        **kwargs: Keyword arguments for the function
    """
    background_tasks.add_task(func, *args, **kwargs)
    logger.info(f"Added background task: {func.__name__}")

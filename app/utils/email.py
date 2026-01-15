"""
Email Service Utilities

This module handles all email-related functionality including OTP generation
and sending emails via SMTP.
"""

import logging
import secrets
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

import aiosmtplib

from app.core.config import settings

logger = logging.getLogger(__name__)


def generate_otp() -> str:
    """
    Generate a cryptographically secure 6-digit OTP.

    Returns:
        str: 6-digit OTP code
    """
    # Generate a secure random 6-digit number
    otp = secrets.randbelow(900000) + 100000
    return str(otp)


def generate_plain_text_email(name: str, otp: str) -> str:
    """
    Generate plain text version of OTP email.

    Args:
        name: User's name
        otp: 6-digit OTP code

    Returns:
        str: Plain text email content
    """
    return f"""
Hello {name},

You have requested to reset your password for your Basic Auth System account.

Your OTP (One-Time Password) is: {otp}

This OTP will expire in {settings.OTP_EXPIRATION_MINUTES} minutes for security reasons.

If you did not request this password reset, please ignore this email.

Best regards,
Basic Auth System Team
    """.strip()


def generate_html_email(name: str, otp: str) -> str:
    """
    Generate HTML version of OTP email with styling.

    Args:
        name: User's name
        otp: 6-digit OTP code

    Returns:
        str: HTML email content
    """
    return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; font-family: Arial, sans-serif;">
    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 10px 10px 0 0;">
            <h1 style="color: white; margin: 0; text-align: center;">Password Reset Request</h1>
        </div>

        <div style="background: #f8f9fa; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #e9ecef;">
            <h2 style="color: #333; margin-top: 0;">Hello {name},</h2>

            <p style="color: #666; font-size: 16px; line-height: 1.5;">
                You have requested to reset your password for your Basic Auth System account.
            </p>

            <div style="background: white; padding: 20px; border-radius: 8px; text-align: center; margin: 20px 0; border: 2px dashed #667eea;">
                <p style="color: #333; margin: 0 0 10px 0; font-size: 14px;">Your OTP (One-Time Password) is:</p>
                <h1 style="color: #667eea; font-size: 32px; margin: 0; letter-spacing: 5px; font-family: 'Courier New', monospace;">
                    {otp}
                </h1>
            </div>

            <div style="background: #fff3cd; border: 1px solid #ffeaa7; padding: 15px; border-radius: 5px; margin: 20px 0;">
                <p style="color: #856404; margin: 0; font-size: 14px;">
                    ⚠️ <strong>Important:</strong> This OTP will expire in <strong>{settings.OTP_EXPIRATION_MINUTES} minutes</strong> for security reasons.
                </p>
            </div>

            <p style="color: #666; font-size: 14px; line-height: 1.5;">
                If you did not request this password reset, please ignore this email. Your account remains secure.
            </p>

            <hr style="border: none; border-top: 1px solid #e9ecef; margin: 20px 0;">

            <p style="color: #999; font-size: 12px; text-align: center; margin: 0;">
                This is an automated email from Basic Auth System. Please do not reply to this email.
            </p>
        </div>
    </div>
</body>
</html>
    """


async def send_otp_email(email: str, name: str) -> tuple[bool, Optional[str], Optional[str]]:
    """
    Send OTP email to user for password reset.

    Args:
        email: User's email address
        name: User's name

    Returns:
        tuple: (success: bool, otp: Optional[str], error: Optional[str])
    """
    try:
        # Generate OTP
        otp = generate_otp()

        # Create message
        message = MIMEMultipart("alternative")
        message["Subject"] = "Password Reset - OTP Verification"
        message["From"] = f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_USER}>"
        message["To"] = email

        # Add plain text and HTML versions
        text_part = MIMEText(generate_plain_text_email(name, otp), "plain")
        html_part = MIMEText(generate_html_email(name, otp), "html")

        message.attach(text_part)
        message.attach(html_part)

        # Send email
        await aiosmtplib.send(
            message,
            hostname=settings.EMAIL_HOST,
            port=settings.EMAIL_PORT,
            username=settings.EMAIL_USER,
            password=settings.EMAIL_PASSWORD,
            use_tls=settings.EMAIL_USE_TLS,
        )

        logger.info(f"OTP email sent successfully to {email}")
        return True, otp, None

    except Exception as e:
        error_msg = f"Failed to send OTP email: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return False, None, error_msg


async def send_custom_email(
    to_email: str,
    subject: str,
    html_content: str,
    text_content: Optional[str] = None,
) -> tuple[bool, Optional[str]]:
    """
    Send a custom email.

    Args:
        to_email: Recipient email address
        subject: Email subject
        html_content: HTML email content
        text_content: Optional plain text content

    Returns:
        tuple: (success: bool, error: Optional[str])
    """
    try:
        message = MIMEMultipart("alternative")
        message["Subject"] = subject
        message["From"] = f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_USER}>"
        message["To"] = to_email

        if text_content:
            message.attach(MIMEText(text_content, "plain"))

        message.attach(MIMEText(html_content, "html"))

        await aiosmtplib.send(
            message,
            hostname=settings.EMAIL_HOST,
            port=settings.EMAIL_PORT,
            username=settings.EMAIL_USER,
            password=settings.EMAIL_PASSWORD,
            use_tls=settings.EMAIL_USE_TLS,
        )

        logger.info(f"Custom email sent successfully to {to_email}")
        return True, None

    except Exception as e:
        error_msg = f"Failed to send email: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return False, error_msg

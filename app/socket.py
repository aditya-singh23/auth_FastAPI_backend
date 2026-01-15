"""
Socket.IO Integration

Real-time WebSocket functionality for AI chatbot using Google Gemini.
Replicates the Socket.IO functionality from Node.js backend.
"""

import logging
from typing import Any

import socketio
from fastapi import FastAPI

from app.core.config import settings

logger = logging.getLogger(__name__)

# Create Socket.IO async server
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins=settings.cors_origins_list,
    logger=settings.DEBUG,
    engineio_logger=settings.DEBUG,
)

# Create ASGI application
sio_app = socketio.ASGIApp(sio, socketio_path="/socket.io")


# Gemini AI Service
class GeminiService:
    """Service for Google Gemini AI chatbot"""

    def __init__(self) -> None:
        """Initialize Gemini service"""
        self.model = None
        self.initialized = False

        if not settings.GEMINI_API_KEY:
            logger.warning("⚠️ Gemini API key not configured - chatbot disabled")
            return

        try:
            import google.generativeai as genai

            genai.configure(api_key=settings.GEMINI_API_KEY)
            self.model = genai.GenerativeModel("gemini-pro")
            self.initialized = True
            logger.info("🤖 Gemini AI service initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini AI: {str(e)}")

    async def generate_response(self, message: str, context: str | None = None) -> str:
        """
        Generate AI response for chat message.

        Args:
            message: User's message
            context: Optional context for the conversation

        Returns:
            str: AI-generated response
        """
        if not self.initialized or not self.model:
            return "Sorry, the AI service is not available. Please check API key configuration."

        try:
            # Create prompt with system context
            system_prompt = """You are a helpful AI assistant integrated into a web application.
            You should be friendly, concise, and helpful. Keep responses conversational and not too long.
            If asked about technical topics, provide clear and practical advice."""

            prompt = system_prompt
            if context:
                prompt += f"\n\nContext: {context}"
            prompt += f"\n\nUser message: {message}"

            # Generate response
            response = await self.model.generate_content_async(prompt)
            return response.text if response.text else "I couldn't generate a response. Please try again."

        except Exception as e:
            logger.error(f"Gemini AI error: {str(e)}", exc_info=True)
            return "I'm experiencing technical difficulties. Please try again in a moment."


# Initialize Gemini service
gemini_service = GeminiService()


# ====================================================================
# SOCKET.IO EVENT HANDLERS
# ====================================================================


@sio.event
async def connect(sid: str, environ: dict[str, Any]) -> None:
    """
    Handle client connection.

    Args:
        sid: Socket ID
        environ: WSGI environment
    """
    logger.info(f"👤 Client connected: {sid}")
    await sio.emit("connection_status", {"status": "connected", "sid": sid}, to=sid)


@sio.event
async def disconnect(sid: str) -> None:
    """
    Handle client disconnection.

    Args:
        sid: Socket ID
    """
    logger.info(f"👋 Client disconnected: {sid}")


@sio.event
async def chat_message(sid: str, data: dict[str, str]) -> None:
    """
    Handle chat message from client.

    Args:
        sid: Socket ID
        data: Message data containing 'message' and optional 'userId'
    """
    try:
        message = data.get("message", "")
        user_id = data.get("userId", "anonymous")

        logger.info(f"💬 Chat message from {user_id} (sid: {sid}): {message}")

        if not message:
            await sio.emit(
                "ai_response",
                {
                    "message": "Please provide a message",
                    "timestamp": None,
                    "type": "error",
                },
                to=sid,
            )
            return

        # Generate AI response
        ai_response = await gemini_service.generate_response(message)

        # Send response back to client
        from datetime import datetime

        await sio.emit(
            "ai_response",
            {
                "message": ai_response,
                "timestamp": datetime.utcnow().isoformat(),
                "type": "ai",
            },
            to=sid,
        )

        logger.info(f"✅ AI response sent to {user_id} (sid: {sid})")

    except Exception as e:
        logger.error(f"❌ Error handling chat message: {str(e)}", exc_info=True)
        await sio.emit(
            "ai_response",
            {
                "message": "Sorry, I encountered an error processing your message.",
                "timestamp": None,
                "type": "error",
            },
            to=sid,
        )


@sio.event
async def typing(sid: str, data: dict[str, str]) -> None:
    """
    Handle typing indicator.

    Args:
        sid: Socket ID
        data: Typing data
    """
    await sio.emit("user_typing", data, skip_sid=sid)


@sio.event
async def stop_typing(sid: str, data: dict[str, str]) -> None:
    """
    Handle stop typing indicator.

    Args:
        sid: Socket ID
        data: Typing data
    """
    await sio.emit("user_stop_typing", data, skip_sid=sid)


logger.info("✅ Socket.IO handlers initialized")

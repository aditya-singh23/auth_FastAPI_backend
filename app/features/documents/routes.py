"""
Document management routes.
"""

import logging
import os
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status, BackgroundTasks, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.middleware import get_current_user
from app.models.user import User
from app.features.documents.repository import DocumentRepository
from app.features.documents.service import DocumentService
from app.interfaces.document import (
    DocumentUploadResponse,
    DocumentResponse,
    DocumentListResponse,
    ProcessingStatusResponse,
)
from app.utils.decorators import log_execution_time
from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Documents"])

# Allowed file types
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "text/plain",
    "text/csv",
    "application/json",
    "text/markdown",
}

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


@router.post("/upload", response_model=dict[str, bool | str | DocumentUploadResponse])
@log_execution_time
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool | str | DocumentUploadResponse]:
    """
    Upload a document (PDF, TXT, CSV, JSON, MD) for processing.
    Uses generator to read file line by line and background task to process asynchronously.

    Args:
        background_tasks: FastAPI background tasks
        file: Uploaded file
        current_user: Current authenticated user
        db: Database session

    Returns:
        dict: Response with upload details
    """
    # Validate file type
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Allowed types: {', '.join(ALLOWED_MIME_TYPES)}",
        )

    # Read file content
    content = await file.read()
    file_size = len(content)

    # Validate file size
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size exceeds maximum allowed size of {MAX_FILE_SIZE / 1024 / 1024}MB",
        )

    # Create uploads directory if not exists
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)

    # Generate unique filename
    file_extension = Path(file.filename or "file.txt").suffix
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = upload_dir / unique_filename

    # Save file to disk
    try:
        with open(file_path, "wb") as f:
            f.write(content)

        logger.info(f"Saved file: {file_path} ({file_size} bytes)")
    except Exception as e:
        logger.error(f"Error saving file: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save file",
        )

    # Create document record
    repository = DocumentRepository(db)
    service = DocumentService(repository)

    try:
        document = await service.save_upload(
            user_id=current_user.id,
            filename=unique_filename,
            file_path=str(file_path),
            file_size=file_size,
            mime_type=file.content_type or "application/octet-stream",
            original_name=file.filename or "unknown",
        )

        await db.commit()

        # Schedule background task to process document using generator
        # This demonstrates the background task functionality
        background_tasks.add_task(service.process_document, document.id)

        logger.info(f"Document {document.id} queued for background processing")

        upload_response = DocumentUploadResponse.model_validate(document)

        return {
            "success": True,
            "message": "Document uploaded successfully and queued for processing",
            "data": upload_response,
        }

    except Exception as e:
        logger.error(f"Error creating document record: {str(e)}", exc_info=True)
        # Clean up file on error
        if file_path.exists():
            file_path.unlink()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create document record",
        )


@router.get("/", response_model=dict[str, bool | str | DocumentListResponse])
@log_execution_time
async def get_documents(
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool | str | DocumentListResponse]:
    """
    Get paginated list of user's documents.

    Args:
        page: Page number (1-indexed)
        limit: Items per page
        current_user: Current authenticated user
        db: Database session

    Returns:
        dict: Response with paginated documents
    """
    repository = DocumentRepository(db)
    service = DocumentService(repository)

    documents = await service.get_user_documents(current_user.id, page, limit)

    return {
        "success": True,
        "message": "Documents retrieved successfully",
        "data": documents,
    }


@router.get("/{document_id}", response_model=dict[str, bool | str | DocumentResponse])
@log_execution_time
async def get_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool | str | DocumentResponse]:
    """
    Get document details by ID.

    Args:
        document_id: Document ID
        current_user: Current authenticated user
        db: Database session

    Returns:
        dict: Response with document details
    """
    repository = DocumentRepository(db)
    service = DocumentService(repository)

    document = await service.get_document_by_id(document_id, current_user.id)

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    return {
        "success": True,
        "message": "Document retrieved successfully",
        "data": document,
    }


@router.get("/{document_id}/status", response_model=dict[str, bool | str | ProcessingStatusResponse])
@log_execution_time
async def get_processing_status(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool | str | ProcessingStatusResponse]:
    """
    Get document processing status.

    Args:
        document_id: Document ID
        current_user: Current authenticated user
        db: Database session

    Returns:
        dict: Response with processing status
    """
    repository = DocumentRepository(db)
    service = DocumentService(repository)

    document = await service.get_document_by_id(document_id, current_user.id)

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    # Calculate progress
    progress = 0.0
    if document.lineCount > 0:
        progress = (document.processedLines / document.lineCount) * 100

    status_response = ProcessingStatusResponse(
        id=document.id,
        status=document.status,
        lineCount=document.lineCount,
        processedLines=document.processedLines,
        progress=round(progress, 2),
        errorMessage=document.errorMessage,
        completedAt=document.processedAt,
    )

    return {
        "success": True,
        "message": "Processing status retrieved successfully",
        "data": status_response,
    }


@router.delete("/{document_id}", response_model=dict[str, bool | str])
@log_execution_time
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, bool | str]:
    """
    Delete a document.

    Args:
        document_id: Document ID
        current_user: Current authenticated user
        db: Database session

    Returns:
        dict: Response with deletion status
    """
    repository = DocumentRepository(db)
    service = DocumentService(repository)

    deleted = await service.delete_document(document_id, current_user.id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found",
        )

    return {
        "success": True,
        "message": "Document deleted successfully",
    }

"""
Document-related interfaces and schemas with strict typing.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class DocumentUploadResponse(BaseModel):
    """Response schema for document upload"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    originalName: str
    fileSize: int
    mimeType: str
    status: str
    createdAt: datetime


class DocumentResponse(BaseModel):
    """Response schema for document details"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    userId: int
    filename: str
    originalName: str
    filePath: str
    fileSize: int
    mimeType: str
    status: str
    lineCount: int
    processedLines: int
    extractedText: Optional[str] = None
    errorMessage: Optional[str] = None
    createdAt: datetime
    updatedAt: datetime
    processedAt: Optional[datetime] = None


class DocumentListResponse(BaseModel):
    """Response schema for list of documents"""

    items: list[DocumentResponse]
    total: int
    page: int
    limit: int
    hasMore: bool


class ProcessingStatusResponse(BaseModel):
    """Response schema for processing status"""

    id: int
    status: str
    lineCount: int
    processedLines: int
    progress: float = Field(ge=0.0, le=100.0)
    errorMessage: Optional[str] = None
    completedAt: Optional[datetime] = None

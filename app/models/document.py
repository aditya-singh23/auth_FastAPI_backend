"""
Document model for file uploads and processing.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, Enum as SQLEnum, ForeignKey
from sqlalchemy.orm import relationship
import enum

from app.models.user import Base


class ProcessingStatus(str, enum.Enum):
    """Processing status enumeration"""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Document(Base):
    """
    Document model for file uploads.
    """

    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    userId = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    originalName = Column(String(255), nullable=False)
    filePath = Column(String(500), nullable=False)
    fileSize = Column(Integer, nullable=False)
    mimeType = Column(String(100), nullable=False)
    status = Column(
        SQLEnum(ProcessingStatus, values_callable=lambda x: [e.value for e in x]),
        default=ProcessingStatus.PENDING,
        nullable=False,
        index=True,
    )
    lineCount = Column(Integer, default=0)
    processedLines = Column(Integer, default=0)
    extractedText = Column(Text, nullable=True)
    errorMessage = Column(Text, nullable=True)
    createdAt = Column(DateTime, default=datetime.utcnow, nullable=False)
    updatedAt = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    processedAt = Column(DateTime, nullable=True)

    user = relationship("User", backref="documents")

    def __repr__(self) -> str:
        return f"<Document {self.filename} - {self.status}>"

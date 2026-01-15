"""
Document repository for database operations.
"""

import logging
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update

from app.models.document import Document, ProcessingStatus
from app.utils.decorators import log_execution_time

logger = logging.getLogger(__name__)


class DocumentRepository:
    """Repository for document database operations"""

    def __init__(self, db: AsyncSession):
        """
        Initialize repository with database session.

        Args:
            db: Async database session
        """
        self.db = db

    @log_execution_time
    async def create_document(
        self,
        user_id: int,
        filename: str,
        original_name: str,
        file_path: str,
        file_size: int,
        mime_type: str,
    ) -> Document:
        """
        Create a new document record.

        Args:
            user_id: User ID
            filename: Stored filename
            original_name: Original filename
            file_path: File path on disk
            file_size: File size in bytes
            mime_type: MIME type

        Returns:
            Created document
        """
        document = Document(
            userId=user_id,
            filename=filename,
            originalName=original_name,
            filePath=file_path,
            fileSize=file_size,
            mimeType=mime_type,
            status=ProcessingStatus.PENDING,
        )
        self.db.add(document)
        await self.db.flush()
        await self.db.refresh(document)

        logger.info(f"Created document: {document.filename} for user {user_id}")
        return document

    @log_execution_time
    async def find_by_id(self, document_id: int) -> Optional[Document]:
        """
        Find document by ID.

        Args:
            document_id: Document ID

        Returns:
            Document if found, None otherwise
        """
        result = await self.db.execute(select(Document).where(Document.id == document_id))
        return result.scalar_one_or_none()

    @log_execution_time
    async def find_user_documents(
        self, user_id: int, skip: int = 0, limit: int = 20
    ) -> list[Document]:
        """
        Get paginated list of user's documents.

        Args:
            user_id: User ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of documents
        """
        result = await self.db.execute(
            select(Document)
            .where(Document.userId == user_id)
            .order_by(Document.createdAt.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    @log_execution_time
    async def count_user_documents(self, user_id: int) -> int:
        """
        Count user's documents.

        Args:
            user_id: User ID

        Returns:
            Total count
        """
        result = await self.db.execute(
            select(func.count(Document.id)).where(Document.userId == user_id)
        )
        count = result.scalar_one()
        return count if count is not None else 0

    @log_execution_time
    async def update_status(
        self,
        document_id: int,
        status: ProcessingStatus,
        line_count: int = 0,
        processed_lines: int = 0,
        error_message: Optional[str] = None,
    ) -> Optional[Document]:
        """
        Update document processing status.

        Args:
            document_id: Document ID
            status: New status
            line_count: Total line count
            processed_lines: Number of processed lines
            error_message: Error message if failed

        Returns:
            Updated document
        """
        from datetime import datetime

        update_data = {
            "status": status,
            "lineCount": line_count,
            "processedLines": processed_lines,
            "updatedAt": datetime.utcnow(),
        }

        if status == ProcessingStatus.COMPLETED or status == ProcessingStatus.FAILED:
            update_data["processedAt"] = datetime.utcnow()

        if error_message:
            update_data["errorMessage"] = error_message

        await self.db.execute(
            update(Document).where(Document.id == document_id).values(**update_data)
        )
        await self.db.commit()

        logger.info(f"Updated document {document_id} status to {status}")
        return await self.find_by_id(document_id)

    @log_execution_time
    async def update_extracted_text(
        self, document_id: int, extracted_text: str
    ) -> Optional[Document]:
        """
        Update document extracted text.

        Args:
            document_id: Document ID
            extracted_text: Extracted text content

        Returns:
            Updated document
        """
        from datetime import datetime

        await self.db.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(extractedText=extracted_text, updatedAt=datetime.utcnow())
        )
        await self.db.commit()

        logger.info(f"Updated extracted text for document {document_id}")
        return await self.find_by_id(document_id)

    @log_execution_time
    async def delete_document(self, document_id: int) -> bool:
        """
        Delete document.

        Args:
            document_id: Document ID

        Returns:
            True if deleted, False otherwise
        """
        document = await self.find_by_id(document_id)
        if not document:
            return False

        await self.db.delete(document)
        await self.db.commit()

        logger.info(f"Deleted document {document_id}")
        return True

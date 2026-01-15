"""
Document service for business logic and file processing.
"""

import logging
import os
from pathlib import Path
from typing import Optional
from datetime import datetime

from app.features.documents.repository import DocumentRepository
from app.models.document import ProcessingStatus, Document
from app.interfaces.document import DocumentResponse, DocumentListResponse
from app.utils.decorators import log_execution_time
from app.utils.generators import read_large_file_lines_async
from app.core.config import settings

logger = logging.getLogger(__name__)


class DocumentService:
    """Service for document management and processing"""

    def __init__(self, repository: DocumentRepository):
        """
        Initialize service with repository.

        Args:
            repository: Document repository
        """
        self.repository = repository

    @log_execution_time
    async def save_upload(
        self,
        user_id: int,
        filename: str,
        file_path: str,
        file_size: int,
        mime_type: str,
        original_name: str,
    ) -> Document:
        """
        Save uploaded document metadata.

        Args:
            user_id: User ID
            filename: Stored filename
            file_path: File path on disk
            file_size: File size in bytes
            mime_type: MIME type
            original_name: Original filename

        Returns:
            Created document
        """
        document = await self.repository.create_document(
            user_id=user_id,
            filename=filename,
            original_name=original_name,
            file_path=file_path,
            file_size=file_size,
            mime_type=mime_type,
        )

        logger.info(f"Saved upload for user {user_id}: {original_name}")
        return document

    @log_execution_time
    async def process_document(self, document_id: int) -> None:
        """
        Process document using generator to read line by line.
        This demonstrates the generator functionality.

        Args:
            document_id: Document ID
        """
        try:
            # Update status to processing
            await self.repository.update_status(
                document_id=document_id,
                status=ProcessingStatus.PROCESSING,
            )

            # Get document
            document = await self.repository.find_by_id(document_id)
            if not document:
                logger.error(f"Document {document_id} not found")
                return

            file_path = Path(document.filePath)
            if not file_path.exists():
                await self.repository.update_status(
                    document_id=document_id,
                    status=ProcessingStatus.FAILED,
                    error_message="File not found on disk",
                )
                return

            line_count = 0
            extracted_lines: list[str] = []

            logger.info(f"Starting to process document {document_id} using generator")

            # Handle PDF files differently
            if document.mimeType == "application/pdf":
                try:
                    import PyPDF2
                    
                    with open(file_path, "rb") as pdf_file:
                        pdf_reader = PyPDF2.PdfReader(pdf_file)
                        total_pages = len(pdf_reader.pages)
                        
                        for page_num in range(total_pages):
                            page = pdf_reader.pages[page_num]
                            text = page.extract_text()
                            
                            # Split text into lines
                            lines = text.split("\n")
                            for line in lines:
                                line_count += 1
                                
                                # Store first 100 lines for preview
                                if line_count <= 100:
                                    extracted_lines.append(line.strip())
                                
                                # Update progress every 50 lines
                                if line_count % 50 == 0:
                                    await self.repository.update_status(
                                        document_id=document_id,
                                        status=ProcessingStatus.PROCESSING,
                                        line_count=line_count,
                                        processed_lines=line_count,
                                    )
                                    logger.info(f"Processed {line_count} lines for document {document_id}")
                    
                    logger.info(f"Processed PDF with {total_pages} pages, {line_count} lines")
                except Exception as pdf_error:
                    logger.error(f"PDF processing error: {str(pdf_error)}")
                    raise
            else:
                # Use generator to read text files line by line
                async for line in read_large_file_lines_async(file_path, chunk_size=8192):
                    line_count += 1
                    
                    # Store first 100 lines for preview
                    if line_count <= 100:
                        extracted_lines.append(line.strip())

                    # Update progress every 50 lines
                    if line_count % 50 == 0:
                        await self.repository.update_status(
                            document_id=document_id,
                            status=ProcessingStatus.PROCESSING,
                            line_count=line_count,
                            processed_lines=line_count,
                        )
                        logger.info(f"Processed {line_count} lines for document {document_id}")

            # Store extracted text (first 100 lines)
            extracted_text = "\n".join(extracted_lines)
            await self.repository.update_extracted_text(document_id, extracted_text)

            # Mark as completed
            await self.repository.update_status(
                document_id=document_id,
                status=ProcessingStatus.COMPLETED,
                line_count=line_count,
                processed_lines=line_count,
            )

            logger.info(
                f"Completed processing document {document_id}: {line_count} lines processed"
            )

        except Exception as e:
            logger.error(f"Error processing document {document_id}: {str(e)}", exc_info=True)
            await self.repository.update_status(
                document_id=document_id,
                status=ProcessingStatus.FAILED,
                error_message=str(e),
            )

    @log_execution_time
    async def get_user_documents(
        self, user_id: int, page: int = 1, limit: int = 20
    ) -> DocumentListResponse:
        """
        Get paginated list of user's documents.

        Args:
            user_id: User ID
            page: Page number (1-indexed)
            limit: Items per page

        Returns:
            Paginated document list
        """
        skip = (page - 1) * limit
        documents = await self.repository.find_user_documents(user_id, skip, limit)
        total = await self.repository.count_user_documents(user_id)

        has_more = (skip + len(documents)) < total

        document_responses = [DocumentResponse.model_validate(doc) for doc in documents]

        logger.info(f"Retrieved {len(documents)} documents for user {user_id} (page {page})")

        return DocumentListResponse(
            items=document_responses,
            total=total,
            page=page,
            limit=limit,
            hasMore=has_more,
        )

    @log_execution_time
    async def get_document_by_id(
        self, document_id: int, user_id: int
    ) -> Optional[DocumentResponse]:
        """
        Get document by ID (with user ownership check).

        Args:
            document_id: Document ID
            user_id: User ID for ownership check

        Returns:
            Document response if found and owned by user
        """
        document = await self.repository.find_by_id(document_id)
        if not document or document.userId != user_id:
            return None

        return DocumentResponse.model_validate(document)

    @log_execution_time
    async def delete_document(self, document_id: int, user_id: int) -> bool:
        """
        Delete document (with user ownership check).

        Args:
            document_id: Document ID
            user_id: User ID for ownership check

        Returns:
            True if deleted, False otherwise
        """
        document = await self.repository.find_by_id(document_id)
        if not document or document.userId != user_id:
            return False

        # Delete file from disk
        file_path = Path(document.filePath)
        if file_path.exists():
            try:
                file_path.unlink()
                logger.info(f"Deleted file: {file_path}")
            except Exception as e:
                logger.error(f"Error deleting file {file_path}: {str(e)}")

        # Delete from database
        return await self.repository.delete_document(document_id)

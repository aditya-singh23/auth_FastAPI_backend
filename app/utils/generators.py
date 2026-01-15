"""
Generator Utilities

This module provides generator functions for efficient file processing and data streaming.
"""

import logging
from pathlib import Path
from typing import AsyncGenerator, Generator

logger = logging.getLogger(__name__)


def read_large_file_lines(file_path: str | Path, chunk_size: int = 8192) -> Generator[str, None, None]:
    """
    Generator to read large files line by line efficiently.

    This generator reads files in chunks to minimize memory usage,
    making it suitable for processing very large files.

    Args:
        file_path: Path to the file to read
        chunk_size: Size of chunks to read at once (default: 8192 bytes)

    Yields:
        str: Each line from the file

    Raises:
        FileNotFoundError: If the file doesn't exist
        PermissionError: If lacking permission to read the file

    Usage:
        for line in read_large_file_lines("large_file.txt"):
            process_line(line)
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if not file_path.is_file():
        raise ValueError(f"Path is not a file: {file_path}")

    logger.info(
        f"Starting to read file: {file_path}",
        extra={"file_path": str(file_path), "chunk_size": chunk_size},
    )

    line_count = 0
    bytes_read = 0

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            buffer = ""

            while True:
                chunk = file.read(chunk_size)
                bytes_read += len(chunk)

                if not chunk:
                    # End of file - yield any remaining content
                    if buffer:
                        line_count += 1
                        yield buffer
                    break

                # Add chunk to buffer
                buffer += chunk

                # Split by newlines and yield complete lines
                lines = buffer.split("\n")

                # Keep the last incomplete line in the buffer
                buffer = lines[-1]

                # Yield all complete lines
                for line in lines[:-1]:
                    line_count += 1
                    yield line

        logger.info(
            f"Completed reading file: {file_path}",
            extra={
                "file_path": str(file_path),
                "lines_read": line_count,
                "bytes_read": bytes_read,
            },
        )

    except Exception as e:
        logger.error(
            f"Error reading file: {file_path} - {str(e)}",
            extra={
                "file_path": str(file_path),
                "lines_read": line_count,
                "bytes_read": bytes_read,
                "error": str(e),
            },
            exc_info=True,
        )
        raise


async def read_large_file_lines_async(
    file_path: str | Path,
    chunk_size: int = 8192,
) -> AsyncGenerator[str, None]:
    """
    Async generator to read large files line by line efficiently.

    This async generator reads files in chunks to minimize memory usage,
    making it suitable for processing very large files in async contexts.

    Args:
        file_path: Path to the file to read
        chunk_size: Size of chunks to read at once (default: 8192 bytes)

    Yields:
        str: Each line from the file

    Raises:
        FileNotFoundError: If the file doesn't exist
        PermissionError: If lacking permission to read the file

    Usage:
        async for line in read_large_file_lines_async("large_file.txt"):
            await process_line(line)
    """
    import aiofiles

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if not file_path.is_file():
        raise ValueError(f"Path is not a file: {file_path}")

    logger.info(
        f"Starting async read of file: {file_path}",
        extra={"file_path": str(file_path), "chunk_size": chunk_size},
    )

    line_count = 0
    bytes_read = 0

    try:
        async with aiofiles.open(file_path, "r", encoding="utf-8") as file:
            buffer = ""

            while True:
                chunk = await file.read(chunk_size)
                bytes_read += len(chunk)

                if not chunk:
                    # End of file - yield any remaining content
                    if buffer:
                        line_count += 1
                        yield buffer
                    break

                # Add chunk to buffer
                buffer += chunk

                # Split by newlines and yield complete lines
                lines = buffer.split("\n")

                # Keep the last incomplete line in the buffer
                buffer = lines[-1]

                # Yield all complete lines
                for line in lines[:-1]:
                    line_count += 1
                    yield line

        logger.info(
            f"Completed async reading file: {file_path}",
            extra={
                "file_path": str(file_path),
                "lines_read": line_count,
                "bytes_read": bytes_read,
            },
        )

    except Exception as e:
        logger.error(
            f"Error in async file reading: {file_path} - {str(e)}",
            extra={
                "file_path": str(file_path),
                "lines_read": line_count,
                "bytes_read": bytes_read,
                "error": str(e),
            },
            exc_info=True,
        )
        raise


def read_file_in_chunks(
    file_path: str | Path,
    chunk_size: int = 8192,
) -> Generator[bytes, None, None]:
    """
    Generator to read files in binary chunks.

    Useful for processing binary files or streaming file content.

    Args:
        file_path: Path to the file to read
        chunk_size: Size of chunks to read at once (default: 8192 bytes)

    Yields:
        bytes: Chunk of file content

    Usage:
        for chunk in read_file_in_chunks("large_file.bin"):
            process_chunk(chunk)
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    logger.info(f"Reading file in chunks: {file_path}", extra={"chunk_size": chunk_size})

    with open(file_path, "rb") as file:
        while True:
            chunk = file.read(chunk_size)
            if not chunk:
                break
            yield chunk

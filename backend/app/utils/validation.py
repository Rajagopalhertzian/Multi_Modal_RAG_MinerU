"""
Input validation utilities.
"""
import magic
from pathlib import Path
from typing import BinaryIO, Optional
from fastapi import HTTPException, status

# Allowed MIME types
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "image/jpeg",
    "image/png",
    "image/gif",
    "image/webp",
    "image/tiff",
}

# File extension to MIME type mapping
EXTENSION_TO_MIME = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".tiff": "image/tiff",
    ".tif": "image/tiff",
}

MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
MAX_SIMPLE_UPLOAD_SIZE = 10 * 1024 * 1024  # 10MB


def validate_file_type(file: BinaryIO, filename: str) -> str:
    """
    Validate file type by checking both extension and magic bytes.
    Returns the detected MIME type.
    """
    # Check extension
    ext = Path(filename).suffix.lower()
    expected_mime = EXTENSION_TO_MIME.get(ext)

    if not expected_mime:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension: {ext}",
        )

    # Check magic bytes
    file.seek(0)
    header = file.read(8192)
    file.seek(0)

    mime = magic.from_buffer(header, mime=True)

    if mime not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {mime}",
        )

    # Verify extension matches content
    if expected_mime != mime:
        # Some formats have multiple valid MIME types
        # Allow common mismatches
        allowed_mismatches = {
            ("image/jpeg", "image/pjpeg"),
            ("image/tiff", "image/tif"),
        }
        if (expected_mime, mime) not in allowed_mismatches and (mime, expected_mime) not in allowed_mismatches:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File extension doesn't match content: {ext} vs {mime}",
            )

    return mime


def validate_file_size(file: BinaryIO, max_size: int = MAX_FILE_SIZE) -> int:
    """
    Validate file size.
    Returns the file size in bytes.
    """
    file.seek(0, 2)  # Seek to end
    size = file.tell()
    file.seek(0)

    if size > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large: {size} bytes (max {max_size})",
        )

    if size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty file",
        )

    return size


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe storage."""
    # Remove path traversal attempts
    filename = Path(filename).name

    # Remove special characters
    import re
    filename = re.sub(r"[^\w\s\-\.]", "", filename)

    # Limit length
    if len(filename) > 255:
        name, ext = Path(filename).stem, Path(filename).suffix
        filename = name[:255 - len(ext)] + ext

    return filename


def validate_pagination(skip: int, limit: int, max_limit: int = 100) -> tuple[int, int]:
    """Validate pagination parameters."""
    if skip < 0:
        skip = 0
    if limit < 1:
        limit = 1
    if limit > max_limit:
        limit = max_limit
    return skip, limit


def validate_uuid_string(value: str, field_name: str = "id") -> UUID:
    """Validate UUID string."""
    from uuid import UUID
    try:
        return UUID(value)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {field_name}: must be a valid UUID",
        )


class ValidationError(Exception):
    """Custom validation error."""
    def __init__(self, message: str, field: Optional[str] = None):
        self.message = message
        self.field = field
        super().__init__(message)
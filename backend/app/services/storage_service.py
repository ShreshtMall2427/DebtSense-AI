"""Secure, append-only versioned file storage with validation and malware/signature checks."""

import hashlib
import os
import re
import uuid
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

ALLOWED_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".java",
    ".go",
    ".rs",
    ".zip",
    ".pdf",
    ".md",
    ".txt",
    ".json",
    ".yaml",
    ".yml",
    ".png",
    ".jpg",
    ".jpeg",
}

BLOCKED_SIGNATURES = (
    b"MZ",  # Windows PE executable
    b"\x7fELF",  # Linux ELF binary
)


def sanitize_filename(filename: str) -> str:
    """Strip path traversal and unsafe characters from uploaded filenames."""
    base = os.path.basename(filename or "upload.bin")
    return re.sub(r"[^A-Za-z0-9._-]", "_", base)


async def validate_and_store_upload(
    file: UploadFile,
    organization_id: str,
    project_id: str,
    version_number: int,
) -> Tuple[str, str, int, str, str]:
    """
    Validate extension, size, and binary signatures, then store in an isolated versioned path.
    Never overwrites existing files.
    Returns (safe_filename, content_type, size_bytes, sha256_hex, storage_key).
    """
    settings = get_settings()
    safe_name = sanitize_filename(file.filename or "attachment.txt")
    ext = Path(safe_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported or unsafe file extension '{ext}'",
        )

    content = await file.read()
    size_bytes = len(content)
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if size_bytes == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty",
        )
    if size_bytes > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB",
        )

    # Basic malware/executable magic-byte check
    if any(content.startswith(sig) for sig in BLOCKED_SIGNATURES):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Security scan blocked executable binary payload",
        )

    sha256_hex = hashlib.sha256(content).hexdigest()
    unique_id = str(uuid.uuid4())[:8]
    storage_key = f"{organization_id}/{project_id}/v{version_number}_{unique_id}_{safe_name}"

    dest_path = Path(settings.LOCAL_STORAGE_PATH) / storage_key
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    dest_path.write_bytes(content)

    return safe_name, (file.content_type or "application/octet-stream"), size_bytes, sha256_hex, storage_key

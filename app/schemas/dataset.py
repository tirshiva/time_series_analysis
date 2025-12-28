"""Pydantic schemas for dataset operations."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class DatasetCreate(BaseModel):
    """Schema for creating a dataset."""

    filename: str = Field(..., description="Name of the uploaded file")
    original_filename: str = Field(..., description="Original filename from user")
    file_path: str = Field(..., description="Path to stored file")
    file_size: int = Field(..., description="File size in bytes")


class DatasetStatus(str, Enum):
    """Enumeration of dataset statuses."""

    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    ERROR = "error"


class DatasetResponse(BaseModel):
    """Schema for dataset response."""

    id: int
    filename: str
    original_filename: str
    file_path: str
    file_size: int
    row_count: Optional[int] = None
    column_count: Optional[int] = None
    columns: Optional[str] = None
    status: str
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        """Pydantic configuration."""

        from_attributes = True


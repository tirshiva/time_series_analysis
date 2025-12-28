"""Pydantic schemas for task operations."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class TaskType(str, Enum):
    """Enumeration of task types."""

    FEATURE_ENGINEERING = "feature_engineering"
    FORECASTING = "forecasting"
    ANALYSIS = "analysis"


class TaskStatus(str, Enum):
    """Enumeration of task statuses."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskCreate(BaseModel):
    """Schema for creating a task."""

    dataset_id: int = Field(..., description="ID of the dataset to process")
    task_type: str = Field(..., description="Type of task to perform")


class TaskResponse(BaseModel):
    """Schema for task response."""

    id: int
    task_id: str
    dataset_id: int
    task_type: str
    status: str
    result: Optional[str] = None
    error_message: Optional[str] = None
    progress: int = Field(ge=0, le=100, description="Progress percentage")
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        """Pydantic configuration."""

        from_attributes = True


class TaskResult(BaseModel):
    """Schema for task result data."""

    task_id: str
    status: str
    progress: int
    result: Optional[dict[str, Any]] = None
    error_message: Optional[str] = None


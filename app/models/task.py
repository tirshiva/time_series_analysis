"""Task model for tracking Celery background tasks."""

from datetime import datetime
from typing import Optional

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Task(Base):
    """Task model for tracking background processing tasks."""

    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(String(255), unique=True, nullable=False, index=True)  # Celery task ID
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False, index=True)
    task_type = Column(String(100), nullable=False)  # feature_engineering, forecasting, analysis
    status = Column(String(50), default="pending", index=True)  # pending, processing, completed, failed
    result = Column(Text, nullable=True)  # JSON string of results
    error_message = Column(Text, nullable=True)
    progress = Column(Integer, default=0)  # 0-100
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)

    # Relationships
    dataset = relationship("Dataset", back_populates="tasks")

    def __repr__(self) -> str:
        """String representation of the task."""
        return f"<Task(id={self.id}, task_id='{self.task_id}', type='{self.task_type}', status='{self.status}')>"


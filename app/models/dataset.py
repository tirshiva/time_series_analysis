"""Dataset model for storing uploaded time series data."""

from datetime import datetime
from typing import Optional

from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.orm import relationship

from app.core.database import Base


class Dataset(Base):
    """Dataset model representing uploaded time series data."""

    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False, index=True)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)
    row_count = Column(Integer, nullable=True)
    column_count = Column(Integer, nullable=True)
    columns = Column(Text, nullable=True)  # JSON string of column names
    status = Column(String(50), default="uploaded", index=True)  # uploaded, processing, processed, error
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    tasks = relationship("Task", back_populates="dataset", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        """String representation of the dataset."""
        return f"<Dataset(id={self.id}, filename='{self.filename}', status='{self.status}')>"


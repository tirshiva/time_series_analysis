"""Service layer for dataset operations."""

import json
from pathlib import Path
from typing import Optional

import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import DataValidationError, FileProcessingError
from app.core.logging import get_logger
from app.models.dataset import Dataset
from app.schemas.dataset import DatasetCreate

settings = get_settings()
logger = get_logger(__name__)


def create_dataset(db: Session, dataset_data: DatasetCreate) -> Dataset:
    """Create a new dataset record in the database."""
    dataset = Dataset(**dataset_data.model_dump())
    db.add(dataset)
    db.commit()
    db.refresh(dataset)
    logger.info(f"Created dataset {dataset.id} for file {dataset.filename}")
    return dataset


def get_dataset(db: Session, dataset_id: int) -> Optional[Dataset]:
    """Get a dataset by ID."""
    return db.query(Dataset).filter(Dataset.id == dataset_id).first()


def get_all_datasets(db: Session, skip: int = 0, limit: int = 100) -> list[Dataset]:
    """Get all datasets with pagination."""
    return db.query(Dataset).offset(skip).limit(limit).all()


def update_dataset_status(
    db: Session, dataset_id: int, status: str, error_message: Optional[str] = None
) -> Dataset:
    """Update dataset status."""
    dataset = get_dataset(db, dataset_id)
    if not dataset:
        raise DataValidationError(f"Dataset {dataset_id} not found")

    dataset.status = status
    if error_message:
        dataset.error_message = error_message
    db.commit()
    db.refresh(dataset)
    logger.info(f"Updated dataset {dataset_id} status to {status}")
    return dataset


def validate_csv_file(file_path: Path) -> dict:
    """Validate and analyze a CSV file."""
    try:
        df = pd.read_csv(file_path, nrows=1000)  # Read first 1000 rows for validation

        # Basic validation
        if df.empty:
            raise DataValidationError("CSV file is empty")

        if df.shape[1] < 2:
            raise DataValidationError("CSV must have at least 2 columns")

        # Check for date/time column
        date_columns = []
        for col in df.columns:
            if df[col].dtype == "object":
                try:
                    pd.to_datetime(df[col].head(10))
                    date_columns.append(col)
                except (ValueError, TypeError):
                    pass

        if not date_columns:
            raise DataValidationError("CSV must contain at least one date/time column")

        # Get full row count
        full_df = pd.read_csv(file_path)
        row_count = len(full_df)

        return {
            "row_count": row_count,
            "column_count": len(df.columns),
            "columns": json.dumps(df.columns.tolist()),
            "date_columns": date_columns,
        }
    except pd.errors.EmptyDataError:
        raise FileProcessingError("CSV file is empty or corrupted")
    except Exception as e:
        raise FileProcessingError(f"Error validating CSV: {str(e)}")


def update_dataset_metadata(db: Session, dataset_id: int, metadata: dict) -> Dataset:
    """Update dataset with metadata from validation."""
    dataset = get_dataset(db, dataset_id)
    if not dataset:
        raise DataValidationError(f"Dataset {dataset_id} not found")

    dataset.row_count = metadata.get("row_count")
    dataset.column_count = metadata.get("column_count")
    dataset.columns = metadata.get("columns")
    db.commit()
    db.refresh(dataset)
    return dataset


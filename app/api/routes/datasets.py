"""API routes for dataset operations."""

from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.core.config import get_settings
from app.core.exceptions import DataValidationError, FileProcessingError
from app.core.logging import get_logger
from app.schemas.dataset import DatasetCreate, DatasetResponse
from app.services.dataset_service import create_dataset, get_all_datasets, get_dataset
from app.tasks.processing import process_dataset_upload

settings = get_settings()
logger = get_logger(__name__)

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.post("/upload", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload a CSV file for time series analysis."""
    try:
        # Validate file type
        if not file.filename.endswith(".csv"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only CSV files are supported",
            )

        # Validate file size
        file_content = await file.read()
        file_size = len(file_content)
        if file_size > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File size exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE} bytes",
            )

        # Create upload directory
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)

        # Save file
        import uuid

        file_id = str(uuid.uuid4())
        file_extension = Path(file.filename).suffix
        saved_filename = f"{file_id}{file_extension}"
        file_path = upload_dir / saved_filename

        with open(file_path, "wb") as f:
            f.write(file_content)

        # Create dataset record
        dataset_data = DatasetCreate(
            filename=saved_filename,
            original_filename=file.filename,
            file_path=str(file_path),
            file_size=file_size,
        )
        dataset = create_dataset(db, dataset_data)

        # Trigger background processing
        process_dataset_upload.delay(dataset.id)

        logger.info(f"Uploaded dataset {dataset.id}: {file.filename}")
        return dataset

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error uploading file: {str(e)}",
        )


@router.get("/", response_model=List[DatasetResponse])
def list_datasets(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List all datasets."""
    datasets = get_all_datasets(db, skip=skip, limit=limit)
    return datasets


@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset_by_id(
    dataset_id: int,
    db: Session = Depends(get_db),
):
    """Get a specific dataset by ID."""
    dataset = get_dataset(db, dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )
    return dataset


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
):
    """Delete a dataset and its associated files."""
    dataset = get_dataset(db, dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )

    # Delete file
    file_path = Path(dataset.file_path)
    if file_path.exists():
        file_path.unlink()

    # Delete from database (cascade will handle tasks)
    db.delete(dataset)
    db.commit()

    logger.info(f"Deleted dataset {dataset_id}")
    return None


"""Background processing tasks for time series analysis."""

import json
from pathlib import Path

from celery import Task
from sqlalchemy.orm import Session

from app.celery_app import celery_app
from app.core.database import SessionLocal
from app.core.exceptions import PipelineError
from app.core.logging import get_logger
from app.pipelines.feature_engineering import FeatureEngineeringPipeline
from app.pipelines.forecasting import ForecastingPipeline
from app.services.dataset_service import update_dataset_metadata, update_dataset_status
from app.services.task_service import update_task_status

logger = get_logger(__name__)


class DatabaseTask(Task):
    """Custom task class that handles database sessions."""

    _db: Session | None = None

    @property
    def db(self) -> Session:
        """Get or create database session."""
        if self._db is None:
            self._db = SessionLocal()
        return self._db

    def after_return(self, *args, **kwargs):
        """Close database session after task completion."""
        if self._db is not None:
            self._db.close()
            self._db = None


@celery_app.task(bind=True, base=DatabaseTask)
def process_dataset_upload(self, dataset_id: int):
    """Process uploaded dataset: validate and extract metadata."""
    task_id = self.request.id
    logger.info(f"Starting dataset processing task {task_id} for dataset {dataset_id}")

    try:
        db = self.db
        from app.services.dataset_service import get_dataset

        # Get dataset
        dataset = get_dataset(db, dataset_id)
        if not dataset:
            raise PipelineError(f"Dataset {dataset_id} not found")

        # Update status
        update_dataset_status(db, dataset_id, "processing")

        # Validate CSV
        file_path = Path(dataset.file_path)
        if not file_path.exists():
            raise PipelineError(f"File not found: {file_path}")

        from app.services.dataset_service import validate_csv_file

        metadata = validate_csv_file(file_path)
        update_dataset_metadata(db, dataset_id, metadata)

        # Update status to processed
        update_dataset_status(db, dataset_id, "processed")

        logger.info(f"Dataset {dataset_id} processed successfully")
        return {"status": "completed", "metadata": metadata}

    except Exception as e:
        logger.error(f"Error processing dataset {dataset_id}: {e}")
        update_dataset_status(self.db, dataset_id, "error", str(e))
        raise


@celery_app.task(bind=True, base=DatabaseTask)
def run_feature_engineering(self, dataset_id: int, date_column: str | None = None):
    """Run feature engineering pipeline on a dataset."""
    task_id = self.request.id
    logger.info(f"Starting feature engineering task {task_id} for dataset {dataset_id}")

    try:
        db = self.db
        from app.services.dataset_service import get_dataset

        # Update task status
        update_task_status(db, task_id, "processing", progress=10)

        # Get dataset
        dataset = get_dataset(db, dataset_id)
        if not dataset:
            raise PipelineError(f"Dataset {dataset_id} not found")

        file_path = Path(dataset.file_path)
        if not file_path.exists():
            raise PipelineError(f"File not found: {file_path}")

        # Run pipeline
        update_task_status(db, task_id, "processing", progress=30)
        pipeline = FeatureEngineeringPipeline(file_path, date_column=date_column)
        pipeline.load_data()
        results = pipeline.process()

        # Save results
        update_task_status(db, task_id, "processing", progress=90)
        result_json = json.dumps(results, default=str)
        update_task_status(db, task_id, "completed", progress=100, result=result_json)

        logger.info(f"Feature engineering completed for dataset {dataset_id}")
        return results

    except Exception as e:
        logger.error(f"Error in feature engineering for dataset {dataset_id}: {e}")
        update_task_status(self.db, task_id, "failed", error_message=str(e))
        raise


@celery_app.task(bind=True, base=DatabaseTask)
def run_forecasting(
    self,
    dataset_id: int,
    date_column: str,
    value_column: str,
    forecast_periods: int = 30,
    model_type: str = "prophet",
):
    """Run forecasting pipeline on a dataset."""
    task_id = self.request.id
    logger.info(f"Starting forecasting task {task_id} for dataset {dataset_id}")

    try:
        db = self.db
        from app.services.dataset_service import get_dataset

        # Update task status
        update_task_status(db, task_id, "processing", progress=10)

        # Get dataset
        dataset = get_dataset(db, dataset_id)
        if not dataset:
            raise PipelineError(f"Dataset {dataset_id} not found")

        file_path = Path(dataset.file_path)
        if not file_path.exists():
            raise PipelineError(f"File not found: {file_path}")

        # Run pipeline
        update_task_status(db, task_id, "processing", progress=30)
        pipeline = ForecastingPipeline(
            file_path,
            date_column=date_column,
            value_column=value_column,
            forecast_periods=forecast_periods,
            model_type=model_type,
        )
        pipeline.load_data()
        results = pipeline.process()

        # Save results
        update_task_status(db, task_id, "processing", progress=90)
        result_json = json.dumps(results, default=str)
        update_task_status(db, task_id, "completed", progress=100, result=result_json)

        logger.info(f"Forecasting completed for dataset {dataset_id}")
        return results

    except Exception as e:
        logger.error(f"Error in forecasting for dataset {dataset_id}: {e}")
        update_task_status(self.db, task_id, "failed", error_message=str(e))
        raise


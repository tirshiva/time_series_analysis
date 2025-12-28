"""API routes for task operations."""

import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.core.logging import get_logger
from app.schemas.task import TaskCreate, TaskResponse, TaskResult
from app.services.task_service import (
    create_task,
    get_task,
    get_task_by_id,
    get_tasks_by_dataset,
    update_task_status,
)
from app.tasks.processing import run_feature_engineering, run_forecasting

logger = get_logger(__name__)

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_processing_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
):
    """Create a new processing task."""
    try:
        # Start Celery task based on type
        if task_data.task_type == "feature_engineering":
            celery_task = run_feature_engineering.delay(task_data.dataset_id)
        elif task_data.task_type == "forecasting":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Forecasting tasks require additional parameters. Use /tasks/forecast endpoint.",
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown task type: {task_data.task_type}",
            )

        # Create task record
        task = create_task(db, task_data, celery_task.id)
        logger.info(f"Created task {task.id} of type {task_data.task_type}")
        return task

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating task: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating task: {str(e)}",
        )


@router.post("/forecast", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_forecast_task(
    dataset_id: int,
    date_column: str,
    value_column: str,
    forecast_periods: int = 30,
    model_type: str = "prophet",
    db: Session = Depends(get_db),
):
    """Create a forecasting task with specific parameters."""
    try:
        # Start Celery task
        celery_task = run_forecasting.delay(
            dataset_id=dataset_id,
            date_column=date_column,
            value_column=value_column,
            forecast_periods=forecast_periods,
            model_type=model_type,
        )

        # Create task record
        task_data = TaskCreate(dataset_id=dataset_id, task_type="forecasting")
        task = create_task(db, task_data, celery_task.id)
        logger.info(f"Created forecast task {task.id} for dataset {dataset_id}")
        return task

    except Exception as e:
        logger.error(f"Error creating forecast task: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating forecast task: {str(e)}",
        )


@router.get("/{task_id}", response_model=TaskResponse)
def get_task_by_celery_id(
    task_id: str,
    db: Session = Depends(get_db),
):
    """Get a task by Celery task ID."""
    task = get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )
    return task


@router.get("/dataset/{dataset_id}", response_model=List[TaskResponse])
def get_tasks_for_dataset(
    dataset_id: int,
    db: Session = Depends(get_db),
):
    """Get all tasks for a specific dataset."""
    tasks = get_tasks_by_dataset(db, dataset_id)
    return tasks


@router.get("/{task_id}/result", response_model=TaskResult)
def get_task_result(
    task_id: str,
    db: Session = Depends(get_db),
):
    """Get task result with parsed JSON."""
    task = get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )

    result_data = None
    if task.result:
        try:
            result_data = json.loads(task.result)
        except json.JSONDecodeError:
            result_data = {"raw": task.result}

    return TaskResult(
        task_id=task.task_id,
        status=task.status,
        progress=task.progress,
        result=result_data,
        error_message=task.error_message,
    )


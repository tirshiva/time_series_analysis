"""Service layer for task operations."""

from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import TaskNotFoundError
from app.core.logging import get_logger
from app.models.task import Task
from app.schemas.task import TaskCreate

logger = get_logger(__name__)


def create_task(db: Session, task_data: TaskCreate, celery_task_id: str) -> Task:
    """Create a new task record in the database."""
    task = Task(
        task_id=celery_task_id,
        dataset_id=task_data.dataset_id,
        task_type=task_data.task_type,
        status="pending",
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    logger.info(f"Created task {task.id} with Celery task ID {celery_task_id}")
    return task


def get_task(db: Session, task_id: str) -> Optional[Task]:
    """Get a task by Celery task ID."""
    return db.query(Task).filter(Task.task_id == task_id).first()


def get_task_by_id(db: Session, task_db_id: int) -> Optional[Task]:
    """Get a task by database ID."""
    return db.query(Task).filter(Task.id == task_db_id).first()


def get_tasks_by_dataset(db: Session, dataset_id: int) -> list[Task]:
    """Get all tasks for a dataset."""
    return db.query(Task).filter(Task.dataset_id == dataset_id).all()


def update_task_status(
    db: Session,
    task_id: str,
    status: str,
    progress: Optional[int] = None,
    result: Optional[str] = None,
    error_message: Optional[str] = None,
) -> Task:
    """Update task status and related fields."""
    task = get_task(db, task_id)
    if not task:
        raise TaskNotFoundError(f"Task {task_id} not found")

    task.status = status
    if progress is not None:
        task.progress = progress
    if result is not None:
        task.result = result
    if error_message is not None:
        task.error_message = error_message
    if status in ["completed", "failed"]:
        task.completed_at = datetime.utcnow()

    db.commit()
    db.refresh(task)
    logger.info(f"Updated task {task_id} status to {status}")
    return task


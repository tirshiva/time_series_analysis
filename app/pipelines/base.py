"""Base pipeline interface and utilities."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict

import pandas as pd

from app.core.logging import get_logger

logger = get_logger(__name__)


class BasePipeline(ABC):
    """Abstract base class for time series processing pipelines."""

    def __init__(self, dataset_path: Path):
        """Initialize pipeline with dataset path."""
        self.dataset_path = dataset_path
        self.data: pd.DataFrame | None = None
        self.results: Dict[str, Any] = {}

    def load_data(self) -> pd.DataFrame:
        """Load data from CSV file."""
        try:
            self.data = pd.read_csv(self.dataset_path)
            logger.info(f"Loaded {len(self.data)} rows from {self.dataset_path}")
            return self.data
        except Exception as e:
            logger.error(f"Error loading data: {e}")
            raise

    @abstractmethod
    def process(self) -> Dict[str, Any]:
        """Process the data and return results."""
        pass

    def validate_data(self) -> bool:
        """Validate that data is loaded and has required structure."""
        if self.data is None:
            raise ValueError("Data not loaded. Call load_data() first.")
        if self.data.empty:
            raise ValueError("Data is empty.")
        return True


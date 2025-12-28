"""Feature engineering pipeline for time series data."""

import json
from pathlib import Path
from typing import Any, Dict

import pandas as pd

from app.core.logging import get_logger
from app.pipelines.base import BasePipeline

logger = get_logger(__name__)


class FeatureEngineeringPipeline(BasePipeline):
    """Pipeline for engineering features from time series data."""

    def __init__(self, dataset_path: Path, date_column: str | None = None):
        """Initialize feature engineering pipeline."""
        super().__init__(dataset_path)
        self.date_column = date_column

    def _detect_date_column(self) -> str:
        """Auto-detect date column in the dataset."""
        if self.date_column and self.date_column in self.data.columns:
            return self.date_column

        for col in self.data.columns:
            if self.data[col].dtype == "object":
                try:
                    pd.to_datetime(self.data[col].head(10))
                    logger.info(f"Auto-detected date column: {col}")
                    return col
                except (ValueError, TypeError):
                    continue

        raise ValueError("No date column found in dataset")

    def _extract_temporal_features(self, df: pd.DataFrame, date_col: str) -> pd.DataFrame:
        """Extract temporal features from date column."""
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col])

        df["year"] = df[date_col].dt.year
        df["month"] = df[date_col].dt.month
        df["day"] = df[date_col].dt.day
        df["day_of_week"] = df[date_col].dt.dayofweek
        df["week_of_year"] = df[date_col].dt.isocalendar().week
        df["quarter"] = df[date_col].dt.quarter
        df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)

        return df

    def _calculate_statistical_features(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate statistical features for numeric columns."""
        numeric_cols = df.select_dtypes(include=["number"]).columns
        stats = {}

        for col in numeric_cols:
            if col in ["year", "month", "day", "day_of_week", "week_of_year", "quarter"]:
                continue

            stats[col] = {
                "mean": float(df[col].mean()),
                "std": float(df[col].std()),
                "min": float(df[col].min()),
                "max": float(df[col].max()),
                "median": float(df[col].median()),
                "skewness": float(df[col].skew()),
                "kurtosis": float(df[col].kurtosis()),
            }

            # Rolling statistics
            if len(df) > 7:
                stats[col]["rolling_mean_7"] = float(df[col].rolling(window=7).mean().iloc[-1])
                stats[col]["rolling_std_7"] = float(df[col].rolling(window=7).std().iloc[-1])

            if len(df) > 30:
                stats[col]["rolling_mean_30"] = float(df[col].rolling(window=30).mean().iloc[-1])
                stats[col]["rolling_std_30"] = float(df[col].rolling(window=30).std().iloc[-1])

        return stats

    def _detect_trends(self, df: pd.DataFrame, value_col: str) -> Dict[str, Any]:
        """Detect trends in the time series."""
        if len(df) < 2:
            return {"trend": "insufficient_data"}

        # Simple linear trend
        x = range(len(df))
        y = df[value_col].values
        slope = float((y[-1] - y[0]) / len(df)) if len(df) > 1 else 0.0

        trend_direction = "increasing" if slope > 0 else "decreasing" if slope < 0 else "stable"
        trend_strength = abs(slope) / (df[value_col].std() + 1e-10)

        return {
            "trend": trend_direction,
            "trend_strength": float(trend_strength),
            "slope": float(slope),
        }

    def process(self) -> Dict[str, Any]:
        """Process the data and engineer features."""
        self.validate_data()
        df = self.data.copy()

        # Detect and process date column
        date_col = self._detect_date_column()
        df = self._extract_temporal_features(df, date_col)

        # Identify value columns (numeric columns excluding temporal features)
        value_columns = [
            col
            for col in df.select_dtypes(include=["number"]).columns
            if col
            not in ["year", "month", "day", "day_of_week", "week_of_year", "quarter", "is_weekend"]
        ]

        if not value_columns:
            raise ValueError("No numeric value columns found in dataset")

        # Calculate features
        statistical_features = self._calculate_statistical_features(df)
        trends = {}
        for col in value_columns:
            trends[col] = self._detect_trends(df, col)

        # Save processed data
        processed_path = self.dataset_path.parent.parent / "processed" / f"features_{self.dataset_path.name}"
        processed_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(processed_path, index=False)

        self.results = {
            "processed_file": str(processed_path),
            "date_column": date_col,
            "value_columns": value_columns,
            "statistical_features": statistical_features,
            "trends": trends,
            "row_count": len(df),
            "feature_count": len(df.columns),
        }

        logger.info(f"Feature engineering completed. Processed {len(df)} rows with {len(df.columns)} features")
        return self.results


"""Forecasting pipeline for time series data."""

import json
from pathlib import Path
from typing import Any, Dict

import pandas as pd
from prophet import Prophet

from app.core.logging import get_logger
from app.pipelines.base import BasePipeline

logger = get_logger(__name__)


class ForecastingPipeline(BasePipeline):
    """Pipeline for forecasting time series data."""

    def __init__(
        self,
        dataset_path: Path,
        date_column: str,
        value_column: str,
        forecast_periods: int = 30,
        model_type: str = "prophet",
    ):
        """Initialize forecasting pipeline."""
        super().__init__(dataset_path)
        self.date_column = date_column
        self.value_column = value_column
        self.forecast_periods = forecast_periods
        self.model_type = model_type
        self.model = None
        self.forecast_df = None

    def _prepare_prophet_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Prepare data for Prophet model."""
        df = df.copy()
        df[self.date_column] = pd.to_datetime(df[self.date_column])
        df = df.sort_values(self.date_column)

        prophet_df = pd.DataFrame(
            {
                "ds": df[self.date_column],
                "y": df[self.value_column],
            }
        )

        # Remove NaN values
        prophet_df = prophet_df.dropna()

        return prophet_df

    def _forecast_prophet(self, df: pd.DataFrame) -> pd.DataFrame:
        """Forecast using Prophet model."""
        logger.info("Training Prophet model...")
        model = Prophet(
            yearly_seasonality=True,
            weekly_seasonality=True,
            daily_seasonality=False,
            changepoint_prior_scale=0.05,
        )
        model.fit(df)

        # Create future dataframe
        future = model.make_future_dataframe(periods=self.forecast_periods)
        forecast = model.predict(future)

        self.model = model
        return forecast

    def _forecast_simple(self, df: pd.DataFrame) -> pd.DataFrame:
        """Simple forecasting using moving average."""
        df = df.copy()
        df[self.date_column] = pd.to_datetime(df[self.date_column])
        df = df.sort_values(self.date_column)

        # Calculate moving average
        window = min(7, len(df) // 4)
        df["ma"] = df[self.value_column].rolling(window=window).mean()

        # Simple linear extrapolation for forecast
        last_value = df[self.value_column].iloc[-1]
        last_ma = df["ma"].iloc[-1]
        trend = (df[self.value_column].iloc[-1] - df[self.value_column].iloc[-window]) / window if window > 0 else 0

        # Generate future dates
        last_date = df[self.date_column].iloc[-1]
        future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=self.forecast_periods, freq="D")

        forecast_values = []
        for i in range(self.forecast_periods):
            forecast_values.append(last_ma + trend * (i + 1))

        forecast_df = pd.DataFrame(
            {
                "ds": future_dates,
                "yhat": forecast_values,
                "yhat_lower": [v * 0.9 for v in forecast_values],
                "yhat_upper": [v * 1.1 for v in forecast_values],
            }
        )

        return forecast_df

    def process(self) -> Dict[str, Any]:
        """Process the data and generate forecasts."""
        self.validate_data()
        df = self.data.copy()

        # Validate columns
        if self.date_column not in df.columns:
            raise ValueError(f"Date column '{self.date_column}' not found in dataset")
        if self.value_column not in df.columns:
            raise ValueError(f"Value column '{self.value_column}' not found in dataset")

        # Prepare and forecast
        if self.model_type == "prophet":
            try:
                prophet_df = self._prepare_prophet_data(df)
                forecast_df = self._forecast_prophet(prophet_df)
            except Exception as e:
                logger.warning(f"Prophet forecasting failed: {e}. Falling back to simple forecasting.")
                forecast_df = self._forecast_simple(df)
        else:
            forecast_df = self._forecast_simple(df)

        # Convert forecast to JSON-serializable format
        forecast_data = {
            "dates": forecast_df["ds"].dt.strftime("%Y-%m-%d").tolist(),
            "forecast": forecast_df["yhat"].tolist(),
            "lower_bound": forecast_df.get("yhat_lower", forecast_df["yhat"] * 0.9).tolist(),
            "upper_bound": forecast_df.get("yhat_upper", forecast_df["yhat"] * 1.1).tolist(),
        }

        # Save forecast results
        forecast_path = (
            self.dataset_path.parent.parent / "processed" / f"forecast_{self.dataset_path.stem}.json"
        )
        forecast_path.parent.mkdir(parents=True, exist_ok=True)
        with open(forecast_path, "w") as f:
            json.dump(forecast_data, f, indent=2)

        self.results = {
            "forecast_file": str(forecast_path),
            "model_type": self.model_type,
            "forecast_periods": self.forecast_periods,
            "forecast_data": forecast_data,
            "metrics": {
                "mean_forecast": float(forecast_df["yhat"].mean()),
                "min_forecast": float(forecast_df["yhat"].min()),
                "max_forecast": float(forecast_df["yhat"].max()),
            },
        }

        logger.info(f"Forecasting completed. Generated {self.forecast_periods} periods of forecasts")
        return self.results


"""Streamlit frontend for Time Series Analysis Platform."""

import json
import time
from pathlib import Path

import os

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

# Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000/api/v1")
REFRESH_INTERVAL = 2  # seconds


def init_session_state():
    """Initialize Streamlit session state."""
    if "datasets" not in st.session_state:
        st.session_state.datasets = []
    if "selected_dataset" not in st.session_state:
        st.session_state.selected_dataset = None
    if "tasks" not in st.session_state:
        st.session_state.tasks = []


def fetch_datasets():
    """Fetch all datasets from API."""
    try:
        response = requests.get(f"{API_BASE_URL}/datasets")
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        st.error(f"Error fetching datasets: {e}")
        return []


def fetch_dataset(dataset_id: int):
    """Fetch a specific dataset."""
    try:
        response = requests.get(f"{API_BASE_URL}/datasets/{dataset_id}")
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        st.error(f"Error fetching dataset: {e}")
        return None


def fetch_tasks(dataset_id: int):
    """Fetch tasks for a dataset."""
    try:
        response = requests.get(f"{API_BASE_URL}/tasks/dataset/{dataset_id}")
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        st.error(f"Error fetching tasks: {e}")
        return []


def fetch_task_result(task_id: str):
    """Fetch task result."""
    try:
        response = requests.get(f"{API_BASE_URL}/tasks/{task_id}/result")
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        st.error(f"Error fetching task result: {e}")
        return None


def upload_file(uploaded_file):
    """Upload a file to the API."""
    try:
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "text/csv")}
        response = requests.post(f"{API_BASE_URL}/datasets/upload", files=files)
        if response.status_code == 201:
            return response.json()
        else:
            st.error(f"Upload failed: {response.text}")
            return None
    except Exception as e:
        st.error(f"Error uploading file: {e}")
        return None


def create_task(dataset_id: int, task_type: str):
    """Create a processing task."""
    try:
        data = {"dataset_id": dataset_id, "task_type": task_type}
        response = requests.post(f"{API_BASE_URL}/tasks/", json=data)
        if response.status_code == 201:
            return response.json()
        else:
            st.error(f"Task creation failed: {response.text}")
            return None
    except Exception as e:
        st.error(f"Error creating task: {e}")
        return None


def create_forecast_task(dataset_id: int, date_column: str, value_column: str, forecast_periods: int):
    """Create a forecasting task."""
    try:
        params = {
            "dataset_id": dataset_id,
            "date_column": date_column,
            "value_column": value_column,
            "forecast_periods": forecast_periods,
        }
        response = requests.post(f"{API_BASE_URL}/tasks/forecast", params=params)
        if response.status_code == 201:
            return response.json()
        else:
            st.error(f"Forecast task creation failed: {response.text}")
            return None
    except Exception as e:
        st.error(f"Error creating forecast task: {e}")
        return None


def main():
    """Main Streamlit application."""
    st.set_page_config(
        page_title="Time Series Analysis Platform",
        page_icon="📈",
        layout="wide",
    )

    init_session_state()

    st.title("📈 Time Series Analysis Platform")
    st.markdown("Upload CSV files and perform time series analysis, feature engineering, and forecasting")

    # Sidebar
    with st.sidebar:
        st.header("Navigation")
        page = st.radio("Select Page", ["Upload Data", "Datasets", "Analysis"])

    if page == "Upload Data":
        render_upload_page()
    elif page == "Datasets":
        render_datasets_page()
    elif page == "Analysis":
        render_analysis_page()


def render_upload_page():
    """Render the file upload page."""
    st.header("Upload Time Series Data")

    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=["csv"],
        help="Upload a CSV file with time series data. Must include at least one date/time column.",
    )

    if uploaded_file is not None:
        # Preview
        st.subheader("File Preview")
        try:
            df = pd.read_csv(uploaded_file)
            st.dataframe(df.head(10))
            st.info(f"Rows: {len(df)}, Columns: {len(df.columns)}")
        except Exception as e:
            st.error(f"Error reading file: {e}")
            return

        # Upload button
        if st.button("Upload File", type="primary"):
            with st.spinner("Uploading file..."):
                result = upload_file(uploaded_file)
                if result:
                    st.success(f"File uploaded successfully! Dataset ID: {result['id']}")
                    st.json(result)
                    time.sleep(1)
                    st.rerun()


def render_datasets_page():
    """Render the datasets management page."""
    st.header("Datasets")

    # Refresh button
    if st.button("🔄 Refresh"):
        st.rerun()

    # Fetch and display datasets
    datasets = fetch_datasets()

    if not datasets:
        st.info("No datasets found. Upload a file to get started.")
        return

    # Display datasets in a table
    df_datasets = pd.DataFrame(
        [
            {
                "ID": d["id"],
                "Filename": d["original_filename"],
                "Size (KB)": d["file_size"] / 1024,
                "Rows": d.get("row_count", "N/A"),
                "Columns": d.get("column_count", "N/A"),
                "Status": d["status"],
            }
            for d in datasets
        ]
    )
    st.dataframe(df_datasets, use_container_width=True)

    # Dataset selection
    dataset_options = {f"{d['id']} - {d['original_filename']}": d["id"] for d in datasets}
    selected = st.selectbox("Select a dataset to view details", options=list(dataset_options.keys()))

    if selected:
        dataset_id = dataset_options[selected]
        render_dataset_details(dataset_id)


def render_dataset_details(dataset_id: int):
    """Render detailed view of a dataset."""
    st.subheader(f"Dataset Details - ID: {dataset_id}")

    dataset = fetch_dataset(dataset_id)
    if not dataset:
        st.error("Dataset not found")
        return

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Status", dataset["status"])
    with col2:
        st.metric("Rows", dataset.get("row_count", "N/A"))
    with col3:
        st.metric("Columns", dataset.get("column_count", "N/A"))

    # Actions
    st.subheader("Actions")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("🔧 Run Feature Engineering", key="fe_btn"):
            with st.spinner("Creating feature engineering task..."):
                task = create_task(dataset_id, "feature_engineering")
                if task:
                    st.success(f"Task created: {task['task_id']}")

    with col2:
        if st.button("📊 Run Forecasting", key="forecast_btn"):
            # Get column information
            columns = json.loads(dataset.get("columns", "[]")) if dataset.get("columns") else []
            if not columns:
                st.error("Column information not available. Please wait for dataset processing.")
            else:
                with st.expander("Forecasting Parameters"):
                    date_col = st.selectbox("Date Column", options=columns)
                    value_col = st.selectbox("Value Column", options=columns)
                    forecast_periods = st.number_input("Forecast Periods", min_value=1, max_value=365, value=30)

                if st.button("Start Forecasting", key="start_forecast"):
                    with st.spinner("Creating forecasting task..."):
                        task = create_forecast_task(dataset_id, date_col, value_col, forecast_periods)
                        if task:
                            st.success(f"Forecast task created: {task['task_id']}")

    # Tasks
    st.subheader("Tasks")
    tasks = fetch_tasks(dataset_id)
    if tasks:
        df_tasks = pd.DataFrame(
            [
                {
                    "Task ID": t["task_id"][:8] + "...",
                    "Type": t["task_type"],
                    "Status": t["status"],
                    "Progress": f"{t['progress']}%",
                    "Created": t["created_at"],
                }
                for t in tasks
            ]
        )
        st.dataframe(df_tasks, use_container_width=True)
    else:
        st.info("No tasks found for this dataset.")


def render_analysis_page():
    """Render the analysis and visualization page."""
    st.header("Analysis & Visualization")

    # Fetch datasets
    datasets = fetch_datasets()
    if not datasets:
        st.info("No datasets available. Upload a file first.")
        return

    # Dataset selection
    dataset_options = {f"{d['id']} - {d['original_filename']}": d["id"] for d in datasets}
    selected = st.selectbox("Select a dataset", options=list(dataset_options.keys()))

    if not selected:
        return

    dataset_id = dataset_options[selected]
    dataset = fetch_dataset(dataset_id)

    if not dataset or dataset["status"] != "processed":
        st.warning("Dataset is not yet processed. Please wait for processing to complete.")
        return

    # Get tasks
    tasks = fetch_tasks(dataset_id)

    # Feature Engineering Results
    fe_tasks = [t for t in tasks if t["task_type"] == "feature_engineering" and t["status"] == "completed"]
    if fe_tasks:
        st.subheader("Feature Engineering Results")
        latest_fe_task = fe_tasks[-1]
        result = fetch_task_result(latest_fe_task["task_id"])

        if result and result.get("result"):
            fe_data = result["result"]
            st.json(fe_data)

            # Visualize statistical features
            if "statistical_features" in fe_data:
                st.subheader("Statistical Features")
                stats_df = pd.DataFrame(fe_data["statistical_features"]).T
                st.dataframe(stats_df)

    # Forecasting Results
    forecast_tasks = [t for t in tasks if t["task_type"] == "forecasting" and t["status"] == "completed"]
    if forecast_tasks:
        st.subheader("Forecasting Results")
        latest_forecast_task = forecast_tasks[-1]
        result = fetch_task_result(latest_forecast_task["task_id"])

        if result and result.get("result"):
            forecast_data = result["result"]
            forecast_info = forecast_data.get("forecast_data", {})

            if forecast_info:
                # Create forecast visualization
                fig = go.Figure()

                # Forecast line
                fig.add_trace(
                    go.Scatter(
                        x=forecast_info["dates"],
                        y=forecast_info["forecast"],
                        mode="lines",
                        name="Forecast",
                        line=dict(color="blue", width=2),
                    )
                )

                # Confidence intervals
                fig.add_trace(
                    go.Scatter(
                        x=forecast_info["dates"] + forecast_info["dates"][::-1],
                        y=forecast_info["upper_bound"] + forecast_info["lower_bound"][::-1],
                        fill="toself",
                        fillcolor="rgba(0,100,255,0.2)",
                        line=dict(color="rgba(255,255,255,0)"),
                        name="Confidence Interval",
                        showlegend=True,
                    )
                )

                fig.update_layout(
                    title="Time Series Forecast",
                    xaxis_title="Date",
                    yaxis_title="Value",
                    hovermode="x unified",
                    template="plotly_white",
                )

                st.plotly_chart(fig, use_container_width=True)

                # Metrics
                if "metrics" in forecast_data:
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Mean Forecast", f"{forecast_data['metrics']['mean_forecast']:.2f}")
                    with col2:
                        st.metric("Min Forecast", f"{forecast_data['metrics']['min_forecast']:.2f}")
                    with col3:
                        st.metric("Max Forecast", f"{forecast_data['metrics']['max_forecast']:.2f}")


if __name__ == "__main__":
    main()


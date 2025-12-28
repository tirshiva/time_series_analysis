# General Purpose Time Series Analysis Platform

A production-ready time series analysis platform built with FastAPI, Celery, Streamlit, and modern Python practices.

## Architecture

- **Backend**: FastAPI with async endpoints
- **Task Queue**: Celery with Redis broker
- **Frontend**: Streamlit with Plotly visualizations
- **Database**: SQLite with SQLAlchemy ORM
- **Containerization**: Docker and Docker Compose

## Features

- CSV file upload and processing
- Modular time series feature engineering pipeline
- Forecasting with multiple algorithms (Prophet, ARIMA, etc.)
- Asynchronous background task processing
- Real-time status tracking
- Interactive visualizations

## Quick Start

### Using Docker (Recommended)

```bash
docker-compose up --build
```

### Manual Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Start Redis:
```bash
redis-server
```

3. Start Celery worker:
```bash
celery -A app.celery_app worker --loglevel=info
```

4. Start FastAPI backend:
```bash
uvicorn app.main:app --reload
```

5. Start Streamlit frontend:
```bash
streamlit run frontend/app.py
```

## Project Structure

```
ts_p/
├── app/                    # Backend application
│   ├── api/               # FastAPI routes
│   ├── core/              # Configuration, logging, exceptions
│   ├── models/            # SQLAlchemy models
│   ├── schemas/           # Pydantic schemas
│   ├── services/          # Business logic
│   ├── tasks/             # Celery tasks
│   └── pipelines/         # Time series processing pipelines
├── frontend/              # Streamlit application
├── tests/                 # Test suite
├── data/                  # Data storage
└── docker/                # Docker configurations
```

## API Documentation

Once the backend is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## License

MIT


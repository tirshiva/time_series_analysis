# Quick Start Guide

## Prerequisites

- Python 3.11+
- Docker and Docker Compose (for containerized deployment)
- Redis (for local development without Docker)

## Option 1: Docker Deployment (Recommended)

### 1. Clone and Setup
```bash
# Create .env file from example
cp .env.example .env

# Build and start all services
docker-compose up --build
```

### 2. Access Services
- **Frontend**: http://localhost:8501
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Redis**: localhost:6379

### 3. Stop Services
```bash
docker-compose down
```

## Option 2: Local Development

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Setup Environment
```bash
# Copy environment file
cp .env.example .env

# Edit .env if needed (defaults work for local dev)
```

### 3. Start Redis
```bash
# On Linux/Mac
redis-server

# On Windows (if installed)
redis-server
```

### 4. Initialize Database
```bash
python -m scripts.init_db
```

### 5. Start Services

**Terminal 1 - Celery Worker:**
```bash
celery -A app.celery_app worker --loglevel=info
```

**Terminal 2 - FastAPI Backend:**
```bash
uvicorn app.main:app --reload
```

**Terminal 3 - Streamlit Frontend:**
```bash
streamlit run frontend/app.py
```

## Using the Platform

### 1. Upload Data
1. Open http://localhost:8501
2. Navigate to "Upload Data"
3. Select a CSV file with time series data
4. File must have:
   - At least one date/time column
   - At least one numeric value column
   - At least 2 columns total

### 2. Process Data
1. Go to "Datasets" page
2. Select your uploaded dataset
3. Click "Run Feature Engineering" or "Run Forecasting"
4. Monitor task progress

### 3. View Results
1. Go to "Analysis" page
2. Select your dataset
3. View feature engineering statistics
4. View forecasting visualizations

## Example CSV Format

```csv
date,value
2024-01-01,100
2024-01-02,105
2024-01-03,98
...
```

## API Usage Examples

### Upload File
```bash
curl -X POST "http://localhost:8000/api/v1/datasets/upload" \
  -F "file=@your_data.csv"
```

### List Datasets
```bash
curl "http://localhost:8000/api/v1/datasets"
```

### Create Feature Engineering Task
```bash
curl -X POST "http://localhost:8000/api/v1/tasks/" \
  -H "Content-Type: application/json" \
  -d '{"dataset_id": 1, "task_type": "feature_engineering"}'
```

### Create Forecasting Task
```bash
curl -X POST "http://localhost:8000/api/v1/tasks/forecast?dataset_id=1&date_column=date&value_column=value&forecast_periods=30"
```

### Get Task Status
```bash
curl "http://localhost:8000/api/v1/tasks/{task_id}"
```

## Troubleshooting

### Redis Connection Error
- Ensure Redis is running: `redis-cli ping`
- Check REDIS_HOST and REDIS_PORT in .env

### Database Errors
- Run `python -m scripts.init_db` to initialize
- Check DATABASE_URL in .env
- Ensure data directory exists

### Celery Worker Not Processing
- Check Redis connection
- Verify Celery worker is running
- Check logs in `logs/` directory

### Frontend Can't Connect to API
- Verify backend is running on port 8000
- Check API_BASE_URL in frontend/app.py
- Check CORS settings in app/main.py

## Development Tips

### View Logs
```bash
# Docker
docker-compose logs -f

# Local
tail -f logs/app.log
```

### Database Inspection
```bash
# Using SQLite CLI
sqlite3 data/ts_platform.db
.tables
SELECT * FROM datasets;
```

### Celery Monitoring
```bash
# Flower (optional)
pip install flower
celery -A app.celery_app flower
# Access at http://localhost:5555
```

## Next Steps

1. Read [ARCHITECTURE.md](ARCHITECTURE.md) for detailed architecture
2. Explore API documentation at http://localhost:8000/docs
3. Customize pipelines in `app/pipelines/`
4. Add new features following the existing patterns


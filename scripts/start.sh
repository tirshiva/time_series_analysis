#!/bin/bash
# Startup script for local development

# Create necessary directories
mkdir -p data/uploads data/processed logs

# Initialize database
python -m scripts.init_db

# Start Redis (if not running)
# redis-server --daemonize yes

# Start Celery worker in background
celery -A app.celery_app worker --loglevel=info &

# Start FastAPI
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000


# Makefile for Time Series Analysis Platform

.PHONY: help install dev-start docker-build docker-up docker-down docker-logs clean init-db

help:
	@echo "Available commands:"
	@echo "  make install       - Install Python dependencies"
	@echo "  make init-db       - Initialize the database"
	@echo "  make dev-start     - Start all services locally (requires Redis running)"
	@echo "  make docker-build  - Build Docker images"
	@echo "  make docker-up     - Start all services with Docker Compose"
	@echo "  make docker-down   - Stop all services"
	@echo "  make docker-logs   - View Docker logs"
	@echo "  make clean          - Clean up generated files"

install:
	pip install -r requirements.txt

init-db:
	python -m scripts.init_db

dev-start:
	@echo "Starting services..."
	@echo "Make sure Redis is running: redis-server"
	@echo "Starting Celery worker..."
	celery -A app.celery_app worker --loglevel=info &
	@echo "Starting FastAPI..."
	uvicorn app.main:app --reload

docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

clean:
	find . -type d -name __pycache__ -exec rm -r {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.pyd" -delete
	rm -rf .pytest_cache
	rm -rf *.egg-info


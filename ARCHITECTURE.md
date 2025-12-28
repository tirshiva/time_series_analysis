# Architecture Documentation

## Overview

This is a production-ready Time Series Analysis Platform built with modern Python practices, following clean architecture principles and functional programming patterns.

## Architecture Principles

### 1. Asynchronous Processing
- **Never perform heavy computation in request/response cycle**
- All data processing tasks are handled by Celery workers
- FastAPI endpoints return immediately with task IDs
- Clients poll for task status and results

### 2. Type Safety
- **Pydantic models** for all request/response validation
- Type hints throughout the codebase
- Schema validation at API boundaries

### 3. Modular Pipeline
- **Composition over inheritance**
- Base pipeline class with specific implementations
- Easy to extend with new processing types
- Each pipeline is self-contained and testable

### 4. State Management
- **SQLite database** for persistent state
- Task status tracking in database
- Dataset metadata stored for quick access
- Results cached in database

### 5. Exception Handling
- **Custom exception hierarchy**
- Global exception handlers in FastAPI
- Comprehensive logging at all levels
- User-friendly error messages

### 6. Docker Containerization
- **Multi-container setup** with docker-compose
- Separate containers for backend, Celery, frontend, Redis
- Health checks and proper dependencies
- Easy deployment and scaling

## Project Structure

```
ts_p/
├── app/                    # Backend application
│   ├── api/               # FastAPI routes
│   │   ├── routes/        # Route modules
│   │   └── dependencies.py
│   ├── core/              # Core functionality
│   │   ├── config.py      # Configuration (Pydantic Settings)
│   │   ├── database.py    # Database setup
│   │   ├── exceptions.py   # Custom exceptions
│   │   └── logging.py     # Logging configuration
│   ├── models/            # SQLAlchemy models
│   ├── schemas/           # Pydantic schemas
│   ├── services/          # Business logic layer
│   ├── tasks/             # Celery tasks
│   ├── pipelines/         # Time series processing
│   │   ├── base.py        # Base pipeline interface
│   │   ├── feature_engineering.py
│   │   └── forecasting.py
│   ├── celery_app.py      # Celery configuration
│   └── main.py            # FastAPI application
├── frontend/              # Streamlit application
│   └── app.py
├── scripts/               # Utility scripts
├── data/                  # Data storage
│   ├── uploads/           # Uploaded files
│   └── processed/         # Processed results
└── logs/                  # Application logs
```

## Data Flow

### 1. File Upload Flow
```
User → Streamlit → FastAPI → Save File → Create Dataset Record → 
Trigger Celery Task → Return Dataset ID → User polls for status
```

### 2. Processing Flow
```
Celery Task → Load Data → Run Pipeline → Save Results → 
Update Database → Task Complete
```

### 3. Analysis Flow
```
User Request → FastAPI → Query Database → Return Results → 
Streamlit Visualization
```

## Key Components

### Backend (FastAPI)
- **Async endpoints** for file uploads
- **Synchronous endpoints** for data retrieval (lightweight)
- **Pydantic validation** on all inputs
- **Error handling** with custom exceptions
- **CORS enabled** for frontend access

### Celery Workers
- **Background task processing**
- **Progress tracking** via database
- **Error handling** and logging
- **Task retries** on failure
- **Database session management**

### Pipelines
- **BasePipeline**: Abstract interface
- **FeatureEngineeringPipeline**: Temporal and statistical features
- **ForecastingPipeline**: Prophet and simple forecasting models
- **Extensible**: Easy to add new pipeline types

### Frontend (Streamlit)
- **File upload** with preview
- **Dataset management** interface
- **Task monitoring** with status updates
- **Interactive visualizations** with Plotly
- **Real-time updates** via API polling

## Database Schema

### Datasets Table
- `id`: Primary key
- `filename`: Stored filename
- `original_filename`: User's filename
- `file_path`: Path to file
- `file_size`: Size in bytes
- `row_count`, `column_count`: Metadata
- `columns`: JSON string of column names
- `status`: uploaded, processing, processed, error
- `error_message`: Error details if failed
- `created_at`, `updated_at`: Timestamps

### Tasks Table
- `id`: Primary key
- `task_id`: Celery task ID (unique)
- `dataset_id`: Foreign key to datasets
- `task_type`: feature_engineering, forecasting, analysis
- `status`: pending, processing, completed, failed
- `result`: JSON string of results
- `error_message`: Error details if failed
- `progress`: 0-100 percentage
- `created_at`, `updated_at`, `completed_at`: Timestamps

## Configuration

All configuration is managed through:
1. **Environment variables** (via `.env` file)
2. **Pydantic Settings** (type-safe, validated)
3. **Default values** for development

Key settings:
- Database URL
- Redis connection
- File upload limits
- Logging configuration
- CORS origins

## Logging

- **Structured logging** with Loguru
- **Console output** with colors
- **File rotation** (10MB, 7 days retention)
- **Log levels** configurable
- **Contextual information** in all logs

## Error Handling

### Exception Hierarchy
```
TSPlatformException (base)
├── DataValidationError
├── FileProcessingError
├── TaskNotFoundError
└── PipelineError
```

### Error Flow
1. Exception raised in service/pipeline
2. Logged with context
3. Caught by exception handler
4. User-friendly message returned
5. Error details in database (for tasks)

## Testing Strategy

### Unit Tests
- Service layer functions
- Pipeline processing logic
- Data validation

### Integration Tests
- API endpoints
- Database operations
- Celery task execution

### End-to-End Tests
- Full workflow from upload to visualization
- Error scenarios
- Concurrent requests

## Deployment

### Docker Compose
- **Redis**: Message broker and result backend
- **Backend**: FastAPI application
- **Celery**: Worker processes
- **Frontend**: Streamlit application

### Scaling
- **Horizontal scaling**: Add more Celery workers
- **Vertical scaling**: Increase worker resources
- **Database**: Migrate to PostgreSQL for production
- **Caching**: Add Redis caching layer

## Security Considerations

1. **File upload validation**: Type and size checks
2. **SQL injection**: SQLAlchemy ORM prevents this
3. **CORS**: Configured for specific origins
4. **Error messages**: Don't expose internal details
5. **File storage**: Secure file paths, no user access

## Performance Optimizations

1. **Async file uploads**: Non-blocking I/O
2. **Background processing**: Celery workers
3. **Database indexing**: On frequently queried fields
4. **Result caching**: Store in database
5. **Lazy loading**: Load data only when needed

## Future Enhancements

1. **Multiple forecasting models**: ARIMA, LSTM, etc.
2. **Real-time streaming**: WebSocket support
3. **User authentication**: Multi-user support
4. **Advanced visualizations**: More chart types
5. **Export functionality**: Download results
6. **Scheduled tasks**: Periodic analysis
7. **Model persistence**: Save trained models
8. **API rate limiting**: Prevent abuse


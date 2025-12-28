"""Custom exception classes for the application."""


class TSPlatformException(Exception):
    """Base exception for the platform."""

    def __init__(self, message: str, details: dict | None = None):
        """Initialize exception with message and optional details."""
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class DataValidationError(TSPlatformException):
    """Raised when data validation fails."""

    pass


class FileProcessingError(TSPlatformException):
    """Raised when file processing fails."""

    pass


class TaskNotFoundError(TSPlatformException):
    """Raised when a task is not found."""

    pass


class PipelineError(TSPlatformException):
    """Raised when pipeline processing fails."""

    pass


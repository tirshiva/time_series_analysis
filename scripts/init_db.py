"""Script to initialize the database."""

from app.core.database import init_db
from app.core.logging import setup_logging

if __name__ == "__main__":
    setup_logging()
    init_db()
    print("Database initialized successfully!")


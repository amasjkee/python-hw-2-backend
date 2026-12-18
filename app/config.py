"""Application configuration settings."""

import os
from pathlib import Path

DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
DB_PATH = DATA_DIR / "app.db"
RESULTS_DIR = DATA_DIR / "results"
DATABASE_URL = f"sqlite:///{DB_PATH}"
TOKEN_TTL_SECONDS = int(os.getenv("TOKEN_TTL_SECONDS", "3600"))
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "4"))


def ensure_directories() -> None:
    """Create data and results directories if they do not exist."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

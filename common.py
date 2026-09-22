from __future__ import annotations

import os
from pathlib import Path
from sqlalchemy import create_engine

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
MODEL_DIR = PROJECT_ROOT / "models"


def database_url() -> str:
    return os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://risk:risk@localhost:5433/credit_risk",
    )


def engine():
    return create_engine(database_url(), future=True)

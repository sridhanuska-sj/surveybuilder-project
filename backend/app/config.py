"""Application configuration for PulseCraft survey builder."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "pulsecraft.db"


def get_db_path() -> Path:
    """Resolve the SQLite database path from environment or default."""
    raw = os.getenv("PULSECRAFT_DB_PATH")
    if raw:
        return Path(raw)
    return DEFAULT_DB_PATH


ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]

VALID_ROLES = {"creator", "respondent"}
VALID_SURVEY_STATUSES = {"draft", "published", "closed"}
VALID_QUESTION_TYPES = {"short_text", "single_choice", "multiple_choice", "rating"}

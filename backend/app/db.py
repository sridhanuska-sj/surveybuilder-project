"""SQLite persistence layer and synthetic seed data for PulseCraft."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator

from app.config import get_db_path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS surveys (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category TEXT NOT NULL DEFAULT 'General',
    status TEXT NOT NULL CHECK (status IN ('draft', 'published', 'closed')),
    created_by_role TEXT NOT NULL DEFAULT 'creator',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS questions (
    id TEXT PRIMARY KEY,
    survey_id TEXT NOT NULL REFERENCES surveys(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    prompt TEXT NOT NULL,
    question_type TEXT NOT NULL CHECK (question_type IN ('short_text', 'single_choice', 'multiple_choice', 'rating')),
    required INTEGER NOT NULL DEFAULT 1,
    options_json TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS responses (
    id TEXT PRIMARY KEY,
    survey_id TEXT NOT NULL REFERENCES surveys(id) ON DELETE CASCADE,
    respondent_alias TEXT NOT NULL DEFAULT 'anonymous',
    submitted_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS answers (
    id TEXT PRIMARY KEY,
    response_id TEXT NOT NULL REFERENCES responses(id) ON DELETE CASCADE,
    question_id TEXT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    value_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_questions_survey ON questions(survey_id, position);
CREATE INDEX IF NOT EXISTS idx_responses_survey ON responses(survey_id, submitted_at DESC);
CREATE INDEX IF NOT EXISTS idx_answers_response ON answers(response_id);
"""


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def get_connection(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Yield an open SQLite connection that commits or rolls back cleanly."""
    conn = _connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None, seed_if_empty: bool = True) -> None:
    """Create tables if needed and optionally seed fictional starter records."""
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        if seed_if_empty:
            existing = conn.execute("SELECT COUNT(*) AS cnt FROM surveys").fetchone()["cnt"]
            if existing == 0:
                seed_synthetic_data(conn)


def clear_all_data(conn: sqlite3.Connection) -> None:
    """Delete all surveys, questions, responses, and answers (empty-state test)."""
    conn.execute("DELETE FROM answers")
    conn.execute("DELETE FROM responses")
    conn.execute("DELETE FROM questions")
    conn.execute("DELETE FROM surveys")


def seed_synthetic_data(conn: sqlite3.Connection) -> None:
    """Populate purely fictional surveys and synthetic responses for Lumina Civic & Product Lab."""
    now = datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc)

    surveys = [
        {
            "id": "srv_workspace_q4",
            "title": "Hybrid Studio Pulse (Q4)",
            "description": "Quick 3-question check-in on shared studio pods and async collaboration tools at Lumina Lab.",
            "category": "Workspace UX",
            "status": "published",
            "created_at": (now - timedelta(days=3)).isoformat(),
            "updated_at": (now - timedelta(days=1)).isoformat(),
            "questions": [
                {
                    "id": "q_ws_1",
                    "position": 0,
                    "prompt": "How smooth is your weekly studio collaboration?",
                    "question_type": "rating",
                    "required": 1,
                    "options": [],
                },
                {
                    "id": "q_ws_2",
                    "position": 1,
                    "prompt": "Which shared resource helps your workflow most?",
                    "question_type": "single_choice",
                    "required": 1,
                    "options": [
                        "Quiet Focus Pods",
                        "Async Design Board",
                        "Pairing Lounge",
                        "Espresso Station",
                    ],
                },
                {
                    "id": "q_ws_3",
                    "position": 2,
                    "prompt": "One small improvement you would suggest for next sprint?",
                    "question_type": "short_text",
                    "required": 0,
                    "options": [],
                },
            ],
            "responses": [
                {
                    "id": "resp_ws_1",
                    "alias": "studio-desk-04",
                    "submitted_at": (now - timedelta(hours=36)).isoformat(),
                    "answers": {
                        "q_ws_1": 5,
                        "q_ws_2": "Quiet Focus Pods",
                        "q_ws_3": "Add acoustic door seals to Pod B for afternoon pairing calls.",
                    },
                },
                {
                    "id": "resp_ws_2",
                    "alias": "pixel-otter",
                    "submitted_at": (now - timedelta(hours=24)).isoformat(),
                    "answers": {
                        "q_ws_1": 4,
                        "q_ws_2": "Async Design Board",
                        "q_ws_3": "Pin sprint demo links directly at the top of the board.",
                    },
                },
                {
                    "id": "resp_ws_3",
                    "alias": "desk-19",
                    "submitted_at": (now - timedelta(hours=12)).isoformat(),
                    "answers": {
                        "q_ws_1": 4,
                        "q_ws_2": "Quiet Focus Pods",
                        "q_ws_3": "",
                    },
                },
                {
                    "id": "resp_ws_4",
                    "alias": "north-pod-2",
                    "submitted_at": (now - timedelta(hours=4)).isoformat(),
                    "answers": {
                        "q_ws_1": 5,
                        "q_ws_2": "Pairing Lounge",
                        "q_ws_3": "More USB-C docking cables near the whiteboard wall.",
                    },
                },
            ],
        },
        {
            "id": "srv_park_popup",
            "title": "Riverfront Pop-Up Pavilion Feedback",
            "description": "Synthetic community visitor pulse for the fictional Riverfront Pavilion weekend showcase.",
            "category": "Civic Design",
            "status": "published",
            "created_at": (now - timedelta(days=2)).isoformat(),
            "updated_at": (now - timedelta(hours=18)).isoformat(),
            "questions": [
                {
                    "id": "q_pk_1",
                    "position": 0,
                    "prompt": "Which pavilion zone did you spend the most time in?",
                    "question_type": "single_choice",
                    "required": 1,
                    "options": ["Acoustic Stage", "Maker Kiosks", "Botanical Walk"],
                },
                {
                    "id": "q_pk_2",
                    "position": 1,
                    "prompt": "How clear was the directional wayfinding signage?",
                    "question_type": "rating",
                    "required": 1,
                    "options": [],
                },
                {
                    "id": "q_pk_3",
                    "position": 2,
                    "prompt": "Which features should return next season?",
                    "question_type": "multiple_choice",
                    "required": 0,
                    "options": ["Shaded Seating", "Evening Lanterns", "Sketch Workshop", "Bike Valet"],
                },
            ],
            "responses": [
                {
                    "id": "resp_pk_1",
                    "alias": "visitor-108",
                    "submitted_at": (now - timedelta(hours=16)).isoformat(),
                    "answers": {
                        "q_pk_1": "Maker Kiosks",
                        "q_pk_2": 4,
                        "q_pk_3": ["Shaded Seating", "Sketch Workshop"],
                    },
                },
                {
                    "id": "resp_pk_2",
                    "alias": "greenway-walker",
                    "submitted_at": (now - timedelta(hours=6)).isoformat(),
                    "answers": {
                        "q_pk_1": "Botanical Walk",
                        "q_pk_2": 5,
                        "q_pk_3": ["Evening Lanterns", "Bike Valet"],
                    },
                },
            ],
        },
        {
            "id": "srv_reading_nook_draft",
            "title": "Winter Reading Nook Check-In",
            "description": "Draft template ready for review before publishing to community members.",
            "category": "Community",
            "status": "draft",
            "created_at": (now - timedelta(hours=5)).isoformat(),
            "updated_at": (now - timedelta(hours=5)).isoformat(),
            "questions": [
                {
                    "id": "q_rn_1",
                    "position": 0,
                    "prompt": "Which evening hours work best for quiet reading sessions?",
                    "question_type": "single_choice",
                    "required": 1,
                    "options": ["17:00 - 19:00", "19:00 - 21:00", "Weekend Mornings"],
                },
                {
                    "id": "q_rn_2",
                    "position": 1,
                    "prompt": "How cozy is the lighting setup?",
                    "question_type": "rating",
                    "required": 1,
                    "options": [],
                },
            ],
            "responses": [],
        },
    ]

    for survey in surveys:
        conn.execute(
            """
            INSERT INTO surveys (id, title, description, category, status, created_by_role, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 'creator', ?, ?)
            """,
            (
                survey["id"],
                survey["title"],
                survey["description"],
                survey["category"],
                survey["status"],
                survey["created_at"],
                survey["updated_at"],
            ),
        )
        for q in survey["questions"]:
            conn.execute(
                """
                INSERT INTO questions (id, survey_id, position, prompt, question_type, required, options_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    q["id"],
                    survey["id"],
                    q["position"],
                    q["prompt"],
                    q["question_type"],
                    q["required"],
                    json.dumps(q["options"]),
                ),
            )
        for resp in survey["responses"]:
            conn.execute(
                """
                INSERT INTO responses (id, survey_id, respondent_alias, submitted_at)
                VALUES (?, ?, ?, ?)
                """,
                (resp["id"], survey["id"], resp["alias"], resp["submitted_at"]),
            )
            for idx, (qid, val) in enumerate(resp["answers"].items()):
                conn.execute(
                    """
                    INSERT INTO answers (id, response_id, question_id, value_json)
                    VALUES (?, ?, ?, ?)
                    """,
                    (f"{resp['id']}_a_{idx}", resp["id"], qid, json.dumps(val)),
                )

"""Business logic and SQLite operations for PulseCraft."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status

from app.db import clear_all_data, seed_synthetic_data
from app.schemas import (
    AnswerOut,
    QuestionAnalyticsOut,
    QuestionOut,
    ResponseCreate,
    ResponseOut,
    RoleType,
    SurveyCreate,
    SurveyDetailOut,
    SurveyResultsOut,
    SurveyStatus,
    SurveySummaryOut,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def _row_to_question(row: sqlite3.Row) -> QuestionOut:
    return QuestionOut(
        id=row["id"],
        position=row["position"],
        prompt=row["prompt"],
        question_type=row["question_type"],
        required=bool(row["required"]),
        options=json.loads(row["options_json"]),
    )


def _row_to_summary(row: sqlite3.Row) -> SurveySummaryOut:
    return SurveySummaryOut(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        category=row["category"],
        status=row["status"],
        question_count=row["question_count"],
        response_count=row["response_count"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def list_surveys(
    conn: sqlite3.Connection,
    role: RoleType,
    status_filter: str | None = None,
    search: str | None = None,
) -> list[SurveySummaryOut]:
    """List surveys visible to the active role."""
    if role == "respondent" and status_filter in ("draft", "closed"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Respondents can only browse published surveys.",
        )

    clauses: list[str] = []
    params: list[Any] = []

    if role == "respondent":
        clauses.append("s.status = 'published'")
    elif status_filter and status_filter != "all":
        clauses.append("s.status = ?")
        params.append(status_filter)

    if search and search.strip():
        term = f"%{search.strip()}%"
        clauses.append("(s.title LIKE ? OR s.description LIKE ? OR s.category LIKE ?)")
        params.extend([term, term, term])

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"""
        SELECT
            s.*,
            (SELECT COUNT(*) FROM questions q WHERE q.survey_id = s.id) AS question_count,
            (SELECT COUNT(*) FROM responses r WHERE r.survey_id = s.id) AS response_count
        FROM surveys s
        {where_sql}
        ORDER BY s.updated_at DESC, s.created_at DESC
    """
    rows = conn.execute(query, params).fetchall()
    return [_row_to_summary(row) for row in rows]


def get_survey_detail(
    conn: sqlite3.Connection,
    survey_id: str,
    role: RoleType,
) -> SurveyDetailOut:
    """Fetch a survey and its ordered questions with role checks."""
    row = conn.execute(
        """
        SELECT
            s.*,
            (SELECT COUNT(*) FROM questions q WHERE q.survey_id = s.id) AS question_count,
            (SELECT COUNT(*) FROM responses r WHERE r.survey_id = s.id) AS response_count
        FROM surveys s
        WHERE s.id = ?
        """,
        (survey_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Survey not found.")

    if role == "respondent" and row["status"] == "draft":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Draft surveys are restricted to creators.",
        )

    q_rows = conn.execute(
        "SELECT * FROM questions WHERE survey_id = ? ORDER BY position ASC",
        (survey_id,),
    ).fetchall()
    questions = [_row_to_question(qr) for qr in q_rows]
    summary = _row_to_summary(row)
    return SurveyDetailOut(**summary.model_dump(), questions=questions)


def create_survey(conn: sqlite3.Connection, payload: SurveyCreate) -> SurveyDetailOut:
    """Persist a new survey and its ordered questions."""
    survey_id = _new_id("srv")
    now = _utc_now()

    conn.execute(
        """
        INSERT INTO surveys (id, title, description, category, status, created_by_role, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, 'creator', ?, ?)
        """,
        (
            survey_id,
            payload.title,
            payload.description,
            payload.category,
            payload.status,
            now,
            now,
        ),
    )

    for idx, q in enumerate(payload.questions):
        q_id = _new_id("q")
        conn.execute(
            """
            INSERT INTO questions (id, survey_id, position, prompt, question_type, required, options_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                q_id,
                survey_id,
                idx,
                q.prompt,
                q.question_type,
                1 if q.required else 0,
                json.dumps(q.options),
            ),
        )

    return get_survey_detail(conn, survey_id, role="creator")


def update_survey_status(
    conn: sqlite3.Connection,
    survey_id: str,
    new_status: SurveyStatus,
) -> SurveyDetailOut:
    """Update a survey's lifecycle status."""
    existing = conn.execute("SELECT id FROM surveys WHERE id = ?", (survey_id,)).fetchone()
    if existing is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Survey not found.")

    conn.execute(
        "UPDATE surveys SET status = ?, updated_at = ? WHERE id = ?",
        (new_status, _utc_now(), survey_id),
    )
    return get_survey_detail(conn, survey_id, role="creator")


def delete_survey(conn: sqlite3.Connection, survey_id: str) -> None:
    """Delete a survey and cascade its questions, responses, and answers."""
    cur = conn.execute("DELETE FROM surveys WHERE id = ?", (survey_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Survey not found.")


def _validate_answer(question: QuestionOut, raw_value: Any) -> Any:
    """Validate and normalize a single answer against its question schema."""
    qtype = question.question_type

    if qtype == "short_text":
        if raw_value is None:
            text = ""
        elif isinstance(raw_value, str):
            text = raw_value.strip()
        else:
            raise ValueError("Text response must be a string.")
        if question.required and not text:
            raise ValueError("This question requires a response.")
        if len(text) > 500:
            raise ValueError("Text response must be 500 characters or fewer.")
        return text

    if qtype == "rating":
        if raw_value is None or raw_value == "":
            if question.required:
                raise ValueError("Please select a rating from 1 to 5.")
            return None
        if isinstance(raw_value, bool) or not isinstance(raw_value, int):
            raise ValueError("Rating must be an integer between 1 and 5.")
        if raw_value < 1 or raw_value > 5:
            raise ValueError("Rating must be between 1 and 5.")
        return raw_value

    if qtype == "single_choice":
        if raw_value is None or (isinstance(raw_value, str) and not raw_value.strip()):
            if question.required:
                raise ValueError("Please select one option.")
            return ""
        if not isinstance(raw_value, str):
            raise ValueError("Single-choice answer must be a string.")
        if raw_value not in question.options:
            raise ValueError(f"Invalid option '{raw_value}'.")
        return raw_value

    if qtype == "multiple_choice":
        if raw_value is None:
            selected: list[str] = []
        elif isinstance(raw_value, list):
            selected = []
            seen: set[str] = set()
            for item in raw_value:
                if not isinstance(item, str):
                    raise ValueError("Selected options must be strings.")
                if item not in question.options:
                    raise ValueError(f"Invalid option '{item}'.")
                if item not in seen:
                    seen.add(item)
                    selected.append(item)
        else:
            raise ValueError("Multiple-choice answer must be a list of options.")
        if question.required and len(selected) == 0:
            raise ValueError("Please select at least one option.")
        return selected

    raise ValueError(f"Unsupported question type: {qtype}")


def submit_response(
    conn: sqlite3.Connection,
    survey_id: str,
    payload: ResponseCreate,
) -> ResponseOut:
    """Validate and persist a response for a published survey."""
    survey = conn.execute(
        "SELECT id, status FROM surveys WHERE id = ?",
        (survey_id,),
    ).fetchone()
    if survey is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Survey not found.")
    if survey["status"] != "published":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot submit responses to a {survey['status']} survey.",
        )

    q_rows = conn.execute(
        "SELECT * FROM questions WHERE survey_id = ? ORDER BY position ASC",
        (survey_id,),
    ).fetchall()
    questions = [_row_to_question(qr) for qr in q_rows]
    question_map = {q.id: q for q in questions}

    provided: dict[str, Any] = {}
    for item in payload.answers:
        if item.question_id not in question_map:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Unknown question_id '{item.question_id}' for this survey.",
            )
        if item.question_id in provided:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Duplicate answer for question_id '{item.question_id}'.",
            )
        provided[item.question_id] = item.value

    normalized_answers: list[tuple[QuestionOut, Any]] = []
    field_errors: dict[str, str] = {}
    for q in questions:
        raw = provided.get(q.id)
        try:
            clean_val = _validate_answer(q, raw)
            normalized_answers.append((q, clean_val))
        except ValueError as exc:
            field_errors[q.id] = str(exc)

    if field_errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": "One or more answers failed validation.", "fields": field_errors},
        )

    response_id = _new_id("resp")
    submitted_at = _utc_now()
    conn.execute(
        """
        INSERT INTO responses (id, survey_id, respondent_alias, submitted_at)
        VALUES (?, ?, ?, ?)
        """,
        (response_id, survey_id, payload.respondent_alias, submitted_at),
    )

    answer_outs: list[AnswerOut] = []
    for idx, (q, val) in enumerate(normalized_answers):
        ans_id = f"{response_id}_a_{idx}"
        conn.execute(
            """
            INSERT INTO answers (id, response_id, question_id, value_json)
            VALUES (?, ?, ?, ?)
            """,
            (ans_id, response_id, q.id, json.dumps(val)),
        )
        answer_outs.append(
            AnswerOut(
                question_id=q.id,
                prompt=q.prompt,
                question_type=q.question_type,
                value=val,
            )
        )

    return ResponseOut(
        id=response_id,
        survey_id=survey_id,
        respondent_alias=payload.respondent_alias,
        submitted_at=submitted_at,
        answers=answer_outs,
    )


def get_survey_results(conn: sqlite3.Connection, survey_id: str) -> SurveyResultsOut:
    """Return all collected responses and aggregated analytics for a survey."""
    survey = get_survey_detail(conn, survey_id, role="creator")

    resp_rows = conn.execute(
        """
        SELECT id, survey_id, respondent_alias, submitted_at
        FROM responses
        WHERE survey_id = ?
        ORDER BY submitted_at DESC
        """,
        (survey_id,),
    ).fetchall()

    ans_rows = conn.execute(
        """
        SELECT a.response_id, a.question_id, a.value_json
        FROM answers a
        JOIN responses r ON r.id = a.response_id
        WHERE r.survey_id = ?
        """,
        (survey_id,),
    ).fetchall()

    answers_by_resp: dict[str, dict[str, Any]] = {}
    answers_by_question: dict[str, list[tuple[str, Any]]] = {q.id: [] for q in survey.questions}
    alias_by_resp = {r["id"]: r["respondent_alias"] for r in resp_rows}
    time_by_resp = {r["id"]: r["submitted_at"] for r in resp_rows}

    for ar in ans_rows:
        val = json.loads(ar["value_json"])
        answers_by_resp.setdefault(ar["response_id"], {})[ar["question_id"]] = val
        if ar["question_id"] in answers_by_question:
            answers_by_question[ar["question_id"]].append((ar["response_id"], val))

    responses_out: list[ResponseOut] = []
    for rr in resp_rows:
        rid = rr["id"]
        resp_ans_map = answers_by_resp.get(rid, {})
        ans_list = [
            AnswerOut(
                question_id=q.id,
                prompt=q.prompt,
                question_type=q.question_type,
                value=resp_ans_map.get(q.id),
            )
            for q in survey.questions
        ]
        responses_out.append(
            ResponseOut(
                id=rid,
                survey_id=survey_id,
                respondent_alias=rr["respondent_alias"],
                submitted_at=rr["submitted_at"],
                answers=ans_list,
            )
        )

    analytics: list[QuestionAnalyticsOut] = []
    for q in survey.questions:
        items = answers_by_question.get(q.id, [])
        if q.question_type == "rating":
            dist = {str(score): 0 for score in range(1, 6)}
            vals: list[int] = []
            for _, val in items:
                if isinstance(val, int) and 1 <= val <= 5:
                    dist[str(val)] += 1
                    vals.append(val)
            avg = round(sum(vals) / len(vals), 2) if vals else None
            analytics.append(
                QuestionAnalyticsOut(
                    question_id=q.id,
                    prompt=q.prompt,
                    question_type=q.question_type,
                    required=q.required,
                    answered_count=len(vals),
                    average_rating=avg,
                    rating_distribution=dist,
                )
            )
        elif q.question_type in ("single_choice", "multiple_choice"):
            counts = {opt: 0 for opt in q.options}
            answered = 0
            for _, val in items:
                if q.question_type == "single_choice":
                    if isinstance(val, str) and val:
                        answered += 1
                        counts[val] = counts.get(val, 0) + 1
                else:
                    if isinstance(val, list) and val:
                        answered += 1
                        for opt in val:
                            counts[opt] = counts.get(opt, 0) + 1
            analytics.append(
                QuestionAnalyticsOut(
                    question_id=q.id,
                    prompt=q.prompt,
                    question_type=q.question_type,
                    required=q.required,
                    answered_count=answered,
                    option_counts=counts,
                )
            )
        else:
            texts: list[dict[str, str]] = []
            for rid, val in items:
                if isinstance(val, str) and val.strip():
                    texts.append(
                        {
                            "response_id": rid,
                            "respondent_alias": alias_by_resp.get(rid, "anonymous"),
                            "submitted_at": time_by_resp.get(rid, ""),
                            "text": val.strip(),
                        }
                    )
            texts.sort(key=lambda item: item["submitted_at"], reverse=True)
            analytics.append(
                QuestionAnalyticsOut(
                    question_id=q.id,
                    prompt=q.prompt,
                    question_type=q.question_type,
                    required=q.required,
                    answered_count=len(texts),
                    text_responses=texts,
                )
            )

    return SurveyResultsOut(
        survey=survey,
        total_responses=len(responses_out),
        question_analytics=analytics,
        responses=responses_out,
    )


def reset_demo_workspace(conn: sqlite3.Connection) -> list[SurveySummaryOut]:
    """Reset the SQLite database to the initial fictional seed records."""
    clear_all_data(conn)
    seed_synthetic_data(conn)
    return list_surveys(conn, role="creator")


def clear_demo_workspace(conn: sqlite3.Connection) -> None:
    """Clear all records so empty states can be inspected."""
    clear_all_data(conn)

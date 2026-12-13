"""End-to-end API, validation, persistence, and RBAC tests for PulseCraft."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db import init_db
from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Provide an isolated SQLite database per test."""
    db_file = tmp_path / "test_pulsecraft.db"
    monkeypatch.setenv("PULSECRAFT_DB_PATH", str(db_file))
    init_db(db_file, seed_if_empty=True)
    with TestClient(app) as test_client:
        yield test_client


CREATOR = {"X-Workspace-Role": "creator"}
RESPONDENT = {"X-Workspace-Role": "respondent"}


def test_health_and_seeded_surveys(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    # Creator sees all 3 seeded surveys (2 published + 1 draft)
    creator_list = client.get("/api/surveys", headers=CREATOR)
    assert creator_list.status_code == 200
    surveys = creator_list.json()
    assert len(surveys) == 3

    # Respondent only sees the 2 published surveys
    resp_list = client.get("/api/surveys", headers=RESPONDENT)
    assert resp_list.status_code == 200
    assert len(resp_list.json()) == 2
    assert all(s["status"] == "published" for s in resp_list.json())


def test_create_survey_collect_response_and_persistence(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    create_payload = {
        "title": "Prototype Checkout Usability",
        "description": "Short 4-question usability check for synthetic lab testing.",
        "category": "Product",
        "status": "published",
        "questions": [
            {"prompt": "Rate overall clarity", "question_type": "rating", "required": True},
            {
                "prompt": "Preferred theme",
                "question_type": "single_choice",
                "required": True,
                "options": ["Daylight", "Slate"],
            },
            {
                "prompt": "Helpful widgets",
                "question_type": "multiple_choice",
                "required": False,
                "options": ["Preview", "Shortcuts", "Tooltips"],
            },
            {"prompt": "Any friction points?", "question_type": "short_text", "required": False},
        ],
    }

    created = client.post("/api/surveys", json=create_payload, headers=CREATOR)
    assert created.status_code == 201
    survey = created.json()
    survey_id = survey["id"]
    assert survey["question_count"] == 4
    assert survey["response_count"] == 0

    # Newly created survey has clean empty state on results
    empty_results = client.get(f"/api/surveys/{survey_id}/responses", headers=CREATOR)
    assert empty_results.status_code == 200
    assert empty_results.json()["total_responses"] == 0
    assert empty_results.json()["responses"] == []

    # Respondent submits a valid response
    q_ids = [q["id"] for q in survey["questions"]]
    submit_payload = {
        "respondent_alias": "lab-tester-07",
        "answers": [
            {"question_id": q_ids[0], "value": 5},
            {"question_id": q_ids[1], "value": "Daylight"},
            {"question_id": q_ids[2], "value": ["Preview", "Tooltips"]},
            {"question_id": q_ids[3], "value": "Very smooth flow."},
        ],
    }
    submitted = client.post(
        f"/api/surveys/{survey_id}/responses", json=submit_payload, headers=RESPONDENT
    )
    assert submitted.status_code == 201
    assert submitted.json()["respondent_alias"] == "lab-tester-07"

    # Simulate reload/new client reading from same SQLite file
    monkeypatch.setenv("PULSECRAFT_DB_PATH", str(tmp_path / "test_pulsecraft.db"))
    with TestClient(app) as fresh_client:
        results = fresh_client.get(f"/api/surveys/{survey_id}/responses", headers=CREATOR)
        assert results.status_code == 200
        data = results.json()
        assert data["total_responses"] == 1
        assert data["responses"][0]["respondent_alias"] == "lab-tester-07"
        assert data["question_analytics"][0]["average_rating"] == 5.0
        assert data["question_analytics"][1]["option_counts"]["Daylight"] == 1


def test_rbac_enforcement(client: TestClient) -> None:
    # Missing role header defaults to respondent -> blocked from creator endpoints
    assert client.post("/api/surveys", json={}).status_code == 403
    assert client.get("/api/surveys/srv_workspace_q4/responses", headers=RESPONDENT).status_code == 403
    assert (
        client.patch(
            "/api/surveys/srv_workspace_q4/status",
            json={"status": "closed"},
            headers=RESPONDENT,
        ).status_code
        == 403
    )
    assert client.delete("/api/surveys/srv_workspace_q4", headers=RESPONDENT).status_code == 403
    assert client.post("/api/demo/clear", headers=RESPONDENT).status_code == 403
    assert client.post("/api/demo/reset", headers=RESPONDENT).status_code == 403

    # Respondent cannot read draft survey or filter drafts
    assert client.get("/api/surveys/srv_reading_nook_draft", headers=RESPONDENT).status_code == 403
    assert client.get("/api/surveys?status=draft", headers=RESPONDENT).status_code == 403

    # Invalid role header is rejected
    assert client.get("/api/surveys", headers={"X-Workspace-Role": "superuser"}).status_code == 400


def test_invalid_inputs_rejected(client: TestClient) -> None:
    # Survey with < 2 options on single_choice
    bad_survey = client.post(
        "/api/surveys",
        json={
            "title": "Bad Choice Survey",
            "status": "published",
            "questions": [
                {
                    "prompt": "Pick one",
                    "question_type": "single_choice",
                    "required": True,
                    "options": ["OnlyOne"],
                }
            ],
        },
        headers=CREATOR,
    )
    assert bad_survey.status_code == 422

    # Duplicate options rejected
    dup_survey = client.post(
        "/api/surveys",
        json={
            "title": "Duplicate Options",
            "status": "published",
            "questions": [
                {
                    "prompt": "Pick one",
                    "question_type": "single_choice",
                    "required": True,
                    "options": ["Alpha", "alpha"],
                }
            ],
        },
        headers=CREATOR,
    )
    assert dup_survey.status_code == 422

    # Submitting out-of-range rating and missing required field rejected
    bad_resp = client.post(
        "/api/surveys/srv_workspace_q4/responses",
        json={
            "respondent_alias": "desk-01",
            "answers": [
                {"question_id": "q_ws_1", "value": 9},
                {"question_id": "q_ws_2", "value": "Invalid Option"},
            ],
        },
        headers=RESPONDENT,
    )
    assert bad_resp.status_code == 422

    # Email-like personal identifier rejected in alias
    email_resp = client.post(
        "/api/surveys/srv_workspace_q4/responses",
        json={
            "respondent_alias": "alex@realcompany.com",
            "answers": [
                {"question_id": "q_ws_1", "value": 4},
                {"question_id": "q_ws_2", "value": "Quiet Focus Pods"},
            ],
        },
        headers=RESPONDENT,
    )
    assert email_resp.status_code == 422

    # Submitting to draft survey rejected with 409 Conflict
    draft_submit = client.post(
        "/api/surveys/srv_reading_nook_draft/responses",
        json={
            "respondent_alias": "desk-01",
            "answers": [
                {"question_id": "q_rn_1", "value": "17:00 - 19:00"},
                {"question_id": "q_rn_2", "value": 4},
            ],
        },
        headers=RESPONDENT,
    )
    assert draft_submit.status_code == 409


def test_empty_state_clear_and_reset(client: TestClient) -> None:
    cleared = client.post("/api/demo/clear", headers=CREATOR)
    assert cleared.status_code == 204

    empty_list = client.get("/api/surveys", headers=CREATOR)
    assert empty_list.status_code == 200
    assert empty_list.json() == []

    reset = client.post("/api/demo/reset", headers=CREATOR)
    assert reset.status_code == 200
    assert len(reset.json()) == 3

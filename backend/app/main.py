"""FastAPI application entrypoint and role-guarded API endpoints for PulseCraft."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware

from app import services
from app.config import ALLOWED_ORIGINS, VALID_ROLES
from app.db import get_connection, init_db
from app.schemas import (
    ResponseCreate,
    ResponseOut,
    RoleType,
    SurveyCreate,
    SurveyDetailOut,
    SurveyResultsOut,
    SurveyStatusUpdate,
    SurveySummaryOut,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema and fictional starter data on startup."""
    init_db(seed_if_empty=True)
    yield


app = FastAPI(
    title="PulseCraft Survey Builder API",
    description="Standalone prototype for Lumina Civic & Product Lab (fictional synthetic records only).",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_workspace_role(
    x_workspace_role: Annotated[str | None, Header(alias="X-Workspace-Role")] = None,
) -> RoleType:
    """Resolve and validate the simulated workspace role header."""
    if x_workspace_role is None or not x_workspace_role.strip():
        return "respondent"
    normalized = x_workspace_role.strip().lower()
    if normalized not in VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid X-Workspace-Role header. Must be 'creator' or 'respondent'.",
        )
    return normalized  # type: ignore[return-value]


def require_creator(role: Annotated[RoleType, Depends(get_workspace_role)]) -> RoleType:
    """Restrict privileged survey management and analytics endpoints to creators."""
    if role != "creator":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Creator role is required for this operation.",
        )
    return role


@app.get("/api/health")
def health_check() -> dict[str, str]:
    """Liveness check for backend API."""
    return {"status": "ok", "service": "pulsecraft-api"}


@app.get("/api/surveys", response_model=list[SurveySummaryOut])
def list_surveys(
    role: Annotated[RoleType, Depends(get_workspace_role)],
    status_filter: str | None = Query(default="all", alias="status"),
    search: str | None = Query(default=None, max_length=100),
) -> list[SurveySummaryOut]:
    """List surveys filtered by role, status, and search query."""
    with get_connection() as conn:
        return services.list_surveys(conn, role=role, status_filter=status_filter, search=search)


@app.post("/api/surveys", response_model=SurveyDetailOut, status_code=status.HTTP_201_CREATED)
def create_survey(
    payload: SurveyCreate,
    _role: Annotated[RoleType, Depends(require_creator)],
) -> SurveyDetailOut:
    """Create a new short survey (creator only)."""
    with get_connection() as conn:
        return services.create_survey(conn, payload)


@app.get("/api/surveys/{survey_id}", response_model=SurveyDetailOut)
def get_survey(
    survey_id: str,
    role: Annotated[RoleType, Depends(get_workspace_role)],
) -> SurveyDetailOut:
    """Retrieve a survey and its questions (drafts restricted to creator)."""
    with get_connection() as conn:
        return services.get_survey_detail(conn, survey_id, role=role)


@app.patch("/api/surveys/{survey_id}/status", response_model=SurveyDetailOut)
def update_survey_status(
    survey_id: str,
    payload: SurveyStatusUpdate,
    _role: Annotated[RoleType, Depends(require_creator)],
) -> SurveyDetailOut:
    """Transition survey status between draft, published, and closed (creator only)."""
    with get_connection() as conn:
        return services.update_survey_status(conn, survey_id, payload.status)


@app.delete("/api/surveys/{survey_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_survey(
    survey_id: str,
    _role: Annotated[RoleType, Depends(require_creator)],
) -> Response:
    """Delete a survey and its collected responses (creator only)."""
    with get_connection() as conn:
        services.delete_survey(conn, survey_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post(
    "/api/surveys/{survey_id}/responses",
    response_model=ResponseOut,
    status_code=status.HTTP_201_CREATED,
)
def submit_response(
    survey_id: str,
    payload: ResponseCreate,
    _role: Annotated[RoleType, Depends(get_workspace_role)],
) -> ResponseOut:
    """Submit a validated response to a published survey."""
    with get_connection() as conn:
        return services.submit_response(conn, survey_id, payload)


@app.get("/api/surveys/{survey_id}/responses", response_model=SurveyResultsOut)
def get_survey_results(
    survey_id: str,
    _role: Annotated[RoleType, Depends(require_creator)],
) -> SurveyResultsOut:
    """View individual responses and aggregated analytics (creator only)."""
    with get_connection() as conn:
        return services.get_survey_results(conn, survey_id)


@app.post("/api/demo/reset", response_model=list[SurveySummaryOut])
def reset_demo_data(
    _role: Annotated[RoleType, Depends(require_creator)],
) -> list[SurveySummaryOut]:
    """Restore fictional starter surveys and synthetic responses (creator only)."""
    with get_connection() as conn:
        return services.reset_demo_workspace(conn)


@app.post("/api/demo/clear", status_code=status.HTTP_204_NO_CONTENT)
def clear_demo_data(
    _role: Annotated[RoleType, Depends(require_creator)],
) -> Response:
    """Clear all surveys and responses to verify empty states (creator only)."""
    with get_connection() as conn:
        services.clear_demo_workspace(conn)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

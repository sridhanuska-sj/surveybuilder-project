"""Pydantic schemas and dual-side validation rules for PulseCraft."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

RoleType = Literal["creator", "respondent"]
SurveyStatus = Literal["draft", "published", "closed"]
QuestionType = Literal["short_text", "single_choice", "multiple_choice", "rating"]

EMAIL_LIKE_RE = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")


class QuestionInput(BaseModel):
    """Input payload for creating a survey question."""

    prompt: str = Field(..., min_length=3, max_length=240)
    question_type: QuestionType
    required: bool = True
    options: list[str] = Field(default_factory=list)

    @field_validator("prompt")
    @classmethod
    def clean_prompt(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Question prompt must be at least 3 characters.")
        return cleaned

    @field_validator("options")
    @classmethod
    def clean_options(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        seen: set[str] = set()
        for item in value:
            opt = item.strip()
            if not opt:
                continue
            if len(opt) > 100:
                raise ValueError("Each option must be 100 characters or fewer.")
            key = opt.casefold()
            if key in seen:
                raise ValueError(f"Duplicate option '{opt}' is not allowed.")
            seen.add(key)
            cleaned.append(opt)
        return cleaned

    @model_validator(mode="after")
    def validate_options_for_type(self) -> "QuestionInput":
        if self.question_type in ("single_choice", "multiple_choice"):
            if len(self.options) < 2:
                raise ValueError("Choice questions require at least 2 distinct options.")
            if len(self.options) > 8:
                raise ValueError("Choice questions support at most 8 options.")
        else:
            self.options = []
        return self


class SurveyCreate(BaseModel):
    """Input payload for creating a short survey."""

    title: str = Field(..., min_length=3, max_length=120)
    description: str = Field(default="", max_length=500)
    category: str = Field(default="General", min_length=2, max_length=50)
    status: Literal["draft", "published"] = "published"
    questions: list[QuestionInput] = Field(..., min_length=1, max_length=10)

    @field_validator("title", "description", "category")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        if len(value) < 3:
            raise ValueError("Survey title must be at least 3 characters.")
        return value

    @field_validator("category")
    @classmethod
    def validate_category(cls, value: str) -> str:
        if len(value) < 2:
            raise ValueError("Category must be at least 2 characters.")
        return value


class SurveyStatusUpdate(BaseModel):
    """Payload to transition a survey's lifecycle status."""

    status: SurveyStatus


class QuestionOut(BaseModel):
    """Serialized survey question."""

    id: str
    position: int
    prompt: str
    question_type: QuestionType
    required: bool
    options: list[str]


class SurveySummaryOut(BaseModel):
    """Summary card representation of a survey."""

    id: str
    title: str
    description: str
    category: str
    status: SurveyStatus
    question_count: int
    response_count: int
    created_at: str
    updated_at: str


class SurveyDetailOut(SurveySummaryOut):
    """Full survey details including ordered questions."""

    questions: list[QuestionOut]


class AnswerInput(BaseModel):
    """Single answer submitted for a question."""

    question_id: str = Field(..., min_length=1, max_length=64)
    value: Any


class ResponseCreate(BaseModel):
    """Payload for submitting a survey response."""

    respondent_alias: str = Field(default="anonymous", max_length=60)
    answers: list[AnswerInput] = Field(default_factory=list)

    @field_validator("respondent_alias")
    @classmethod
    def validate_alias(cls, value: str) -> str:
        cleaned = value.strip() or "anonymous"
        if len(cleaned) > 60:
            raise ValueError("Respondent handle must be 60 characters or fewer.")
        if EMAIL_LIKE_RE.search(cleaned):
            raise ValueError(
                "Do not enter real email addresses; use a fictional handle such as 'desk-14'."
            )
        return cleaned


class AnswerOut(BaseModel):
    """Persisted answer paired with its question prompt."""

    question_id: str
    prompt: str
    question_type: QuestionType
    value: Any


class ResponseOut(BaseModel):
    """Persisted survey submission."""

    id: str
    survey_id: str
    respondent_alias: str
    submitted_at: str
    answers: list[AnswerOut]


class QuestionAnalyticsOut(BaseModel):
    """Aggregated statistics for a single question."""

    question_id: str
    prompt: str
    question_type: QuestionType
    required: bool
    answered_count: int
    average_rating: float | None = None
    rating_distribution: dict[str, int] | None = None
    option_counts: dict[str, int] | None = None
    text_responses: list[dict[str, str]] | None = None


class SurveyResultsOut(BaseModel):
    """Combined analytics and individual responses for a survey."""

    survey: SurveyDetailOut
    total_responses: int
    question_analytics: list[QuestionAnalyticsOut]
    responses: list[ResponseOut]

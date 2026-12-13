"""Generate the Assessment FS-042 PowerPoint presentation for PulseCraft."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

NAVY = RGBColor(0x0F, 0x17, 0x2A)
SLATE = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x64, 0x74, 0x8B)
BLUE = RGBColor(0x25, 0x63, 0xEB)
TEAL = RGBColor(0x0D, 0x94, 0x88)
EMERALD = RGBColor(0x05, 0x96, 0x69)
ROSE = RGBColor(0xDC, 0x26, 0x26)
BG_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)
BORDER = RGBColor(0xE2, 0xE8, 0xF0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SOFT_BLUE = RGBColor(0xEF, 0xF6, 0xFF)
SOFT_TEAL = RGBColor(0xF0, 0xFD, 0xFA)


def add_header(slide, title: str, subtitle: str, page_num: int) -> None:
    """Render a consistent top bar and slide header."""
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = BG_LIGHT

    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.12))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.32), Inches(11.5), Inches(0.95))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(26)
    p.font.bold = True
    p.font.color.rgb = NAVY

    p2 = tf.add_paragraph()
    p2.text = subtitle
    p2.font.size = Pt(13)
    p2.font.color.rgb = MUTED

    footer = slide.shapes.add_textbox(Inches(0.65), Inches(7.08), Inches(12.0), Inches(0.3))
    fp = footer.text_frame.paragraphs[0]
    fp.text = f"PulseCraft · Assessment FS-042 | Lumina Civic & Product Lab (Simulated) · Slide {page_num} of 8"
    fp.font.size = Pt(10)
    fp.font.color.rgb = MUTED


def add_card(slide, left: float, top: float, width: float, height: float, fill_color: RGBColor = WHITE, border_color: RGBColor = BORDER):
    """Add a rounded card rectangle."""
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = fill_color
    card.line.color.rgb = border_color
    card.line.width = Pt(1)
    return card


def add_bullets(slide, left: float, top: float, width: float, height: float, heading: str, bullets: list[str], heading_color: RGBColor = BLUE) -> None:
    """Add a titled bullet list inside a region."""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = heading
    p0.font.size = Pt(15)
    p0.font.bold = True
    p0.font.color.rgb = heading_color
    p0.space_after = Pt(8)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"•  {b}"
        p.font.size = Pt(12.5)
        p.font.color.rgb = SLATE
        p.space_after = Pt(6)


def add_table(slide, left: float, top: float, width: float, height: float, headers: list[str], rows: list[list[str]], col_widths: list[float]) -> None:
    """Render a clean styled table."""
    table_shape = slide.shapes.add_table(
        len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height)
    )
    table = table_shape.table
    for idx, cw in enumerate(col_widths):
        table.columns[idx].width = Inches(cw)

    for c_idx, h in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        p = cell.text_frame.paragraphs[0]
        p.text = h
        p.font.size = Pt(12)
        p.font.bold = True
        p.font.color.rgb = WHITE

    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if r_idx % 2 == 0 else BG_LIGHT
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(11.5)
            p.font.color.rgb = SLATE


def build_deck(output_path: Path) -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Slide 1: Cover
    s1 = prs.slides.add_slide(blank)
    s1.background.fill.solid()
    s1.background.fill.fore_color.rgb = NAVY

    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.45), Inches(1.1), Inches(0.08))
    accent.fill.solid()
    accent.fill.fore_color.rgb = TEAL
    accent.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(0.8), Inches(1.75), Inches(11.5), Inches(3.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "ASSESSMENT FS-042 | FULLSTACK DEVELOPMENT"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)
    p.space_after = Pt(12)

    p2 = tf.add_paragraph()
    p2.text = "PulseCraft: Short Survey Builder & Response Collector"
    p2.font.size = Pt(38)
    p2.font.bold = True
    p2.font.color.rgb = WHITE
    p2.space_after = Pt(16)

    p3 = tf.add_paragraph()
    p3.text = (
        "Standalone fullstack prototype built for fictional client Lumina Civic & Product Lab.\n"
        "Synthetic data only · Dual-side validation · SQLite persistence · Role-based access control."
    )
    p3.font.size = Pt(16)
    p3.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    meta_card = add_card(s1, 0.8, 5.25, 11.7, 1.25, fill_color=RGBColor(0x1E, 0x29, 0x3B), border_color=RGBColor(0x33, 0x41, 0x55))
    _ = meta_card
    mtb = s1.shapes.add_textbox(Inches(1.05), Inches(5.45), Inches(11.2), Inches(0.9))
    mtf = mtb.text_frame
    mp1 = mtf.paragraphs[0]
    mp1.text = "Stack: React 18 + TypeScript + Vite  |  FastAPI + Pydantic v2  |  SQLite 3  |  Pytest & Vitest"
    mp1.font.size = Pt(14)
    mp1.font.bold = True
    mp1.font.color.rgb = WHITE
    mp1.space_after = Pt(6)
    mp2 = mtf.add_paragraph()
    mp2.text = "Submission Date: 13 December 2026"
    mp2.font.size = Pt(12)
    mp2.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

    # Slide 2: Scenario & 3-Day Execution Plan
    s2 = prs.slides.add_slide(blank)
    add_header(
        s2,
        "Problem Scope & Execution Plan",
        "Narrow end-to-end survey workflow using purely fictional scenarios and synthetic data",
        2,
    )
    add_card(s2, 0.65, 1.45, 5.8, 5.25)
    add_bullets(
        s2,
        0.95,
        1.7,
        5.2,
        4.8,
        "Fictional Client Scenario",
        [
            "Client: Lumina Civic & Product Lab (simulated research group).",
            "Core workflow: Create a short survey (1-10 questions) and collect responses end-to-end.",
            "Pre-seeded synthetic surveys: Hybrid Studio Pulse (Q4), Riverfront Pop-Up Pavilion Feedback, and a draft Winter Reading Nook Check-In.",
            "Privacy guardrails: Fictional handles only (e.g. 'studio-desk-04'); email addresses and personal identifiers are actively rejected.",
            "No real company APIs, credentials, or personal user records.",
        ],
    )
    add_card(s2, 6.75, 1.45, 5.9, 5.25, fill_color=SOFT_BLUE)
    add_bullets(
        s2,
        7.05,
        1.7,
        5.3,
        4.8,
        "Three-Day Execution Plan Alignment",
        [
            "Day 1 — Journey & Data Model: Mapped Creator and Respondent flows; designed 4-table SQLite schema and seeded synthetic records.",
            "Day 2 — UI, API & Persistence: Built FastAPI REST endpoints and React TypeScript screens (Directory, Builder, Collector, Results).",
            "Day 3 — Hardening & Docs: Verified dual-side invalid input rejection, reload persistence, RBAC (403 guards), empty states, tests, and presentation.",
        ],
        heading_color=NAVY,
    )

    # Slide 3: System Architecture & Tech Stack
    s3 = prs.slides.add_slide(blank)
    add_header(
        s3,
        "System Architecture & Tech Stack",
        "Clean three-tier local architecture with typed contracts on both sides",
        3,
    )
    add_card(s3, 0.65, 1.5, 3.8, 4.9)
    add_bullets(
        s3,
        0.9,
        1.75,
        3.3,
        4.4,
        "Frontend (React + TS)",
        [
            "Vite dev server with /api proxy to FastAPI.",
            "Modular views: SurveyList, SurveyBuilder, ResponseCollector, ResultsView.",
            "Live side-by-side preview while authoring questions.",
            "Client-side validators mirror backend constraints.",
            "Simulated Role Switcher sends X-Workspace-Role header.",
        ],
    )
    add_card(s3, 4.75, 1.5, 3.8, 4.9, fill_color=SOFT_TEAL)
    add_bullets(
        s3,
        5.0,
        1.75,
        3.3,
        4.4,
        "Backend API (FastAPI)",
        [
            "Pydantic v2 request/response schemas & 422 validation.",
            "Role dependency guards (require_creator) returning 403.",
            "Lifecycle enforcement: responses allowed only on published surveys (409 otherwise).",
            "Server-side analytics aggregation (averages, counts, text feed).",
        ],
        heading_color=TEAL,
    )
    add_card(s3, 8.85, 1.5, 3.8, 4.9)
    add_bullets(
        s3,
        9.1,
        1.75,
        3.3,
        4.4,
        "Persistence (SQLite 3)",
        [
            "Zero-config local DB (backend/data/pulsecraft.db).",
            "PRAGMA foreign_keys = ON for referential integrity.",
            "Cascading deletes across questions, responses, and answers.",
            "Survives browser refreshes and backend restarts.",
            "Includes demo Clear/Reset endpoints for testing.",
        ],
        heading_color=NAVY,
    )

    # Slide 4: Data Model & API Endpoints
    s4 = prs.slides.add_slide(blank)
    add_header(
        s4,
        "Data Model & REST API Contract",
        "Relational SQLite schema paired with concise RESTful operations",
        4,
    )
    add_table(
        s4,
        0.65,
        1.45,
        5.8,
        4.9,
        ["Table", "Key Fields & Constraints"],
        [
            ["surveys", "id (PK), title (3-120), description, category, status (draft|published|closed), timestamps"],
            ["questions", "id (PK), survey_id (FK cascade), position, prompt, question_type, required, options_json"],
            ["responses", "id (PK), survey_id (FK cascade), respondent_alias (<=60), submitted_at"],
            ["answers", "id (PK), response_id (FK cascade), question_id (FK cascade), value_json"],
        ],
        [1.55, 4.25],
    )
    add_table(
        s4,
        6.75,
        1.45,
        5.9,
        4.9,
        ["Endpoint", "Role & Purpose"],
        [
            ["GET /api/surveys", "Both roles (Respondents see published only)"],
            ["POST /api/surveys", "Creator only — create survey + 1-10 questions"],
            ["GET /api/surveys/{id}", "Both roles (Drafts blocked 403 for Respondent)"],
            ["PATCH /api/surveys/{id}/status", "Creator only — draft / published / closed"],
            ["DELETE /api/surveys/{id}", "Creator only — cascade delete survey"],
            ["POST /api/surveys/{id}/responses", "Both roles — validated submission (published only)"],
            ["GET /api/surveys/{id}/responses", "Creator only — responses + analytics"],
        ],
        [2.75, 3.15],
    )

    # Slide 5: Dual-Side Input Validation
    s5 = prs.slides.add_slide(blank)
    add_header(
        s5,
        "Dual-Side Input Validation",
        "Consistent constraints enforced immediately in the UI and authoritatively on the server",
        5,
    )
    add_table(
        s5,
        0.65,
        1.5,
        12.0,
        5.0,
        ["Workflow Area", "Validation Rule", "Client Enforcement", "Server Enforcement"],
        [
            [
                "Survey Metadata",
                "Title 3-120 chars; Category 2-50 chars; Description <=500 chars",
                "Inline form errors in SurveyBuilder",
                "Pydantic field validators (HTTP 422)",
            ],
            [
                "Question Structure",
                "1-10 questions; Choice types require 2-8 distinct options",
                "validateSurveyDraft() blocks submit",
                "QuestionInput model validator (HTTP 422)",
            ],
            [
                "Fictional Handles",
                "Max 60 chars; rejects email-like patterns (@)",
                "Alias error shown before POST",
                "Regex check in ResponseCreate (HTTP 422)",
            ],
            [
                "Answer Payloads",
                "Required checks, rating 1-5 int, valid option membership, text <=500",
                "Per-question error highlights",
                "_validate_answer() per question (HTTP 422)",
            ],
            [
                "Lifecycle Guard",
                "Responses accepted only when status == 'published'",
                "Closed/Draft UI guard message",
                "submit_response() status check (HTTP 409)",
            ],
        ],
        [2.1, 3.8, 2.9, 3.2],
    )

    # Slide 6: Role-Based Access Control (RBAC)
    s6 = prs.slides.add_slide(blank)
    add_header(
        s6,
        "Role-Based Access Control (Simulated Roles)",
        "Access restriction enforced without real user credentials via X-Workspace-Role",
        6,
    )
    add_card(s6, 0.65, 1.45, 5.8, 2.3, fill_color=SOFT_BLUE)
    add_bullets(
        s6,
        0.9,
        1.65,
        5.3,
        1.9,
        "Creator Role Capabilities",
        [
            "Create, publish, close, and delete surveys.",
            "Inspect draft surveys, individual submissions, charts, and CSV exports.",
            "Reset sample data or clear all records to test empty states.",
        ],
        heading_color=BLUE,
    )
    add_card(s6, 6.85, 1.45, 5.8, 2.3, fill_color=SOFT_TEAL)
    add_bullets(
        s6,
        7.1,
        1.65,
        5.3,
        1.9,
        "Respondent Role Restrictions",
        [
            "Can browse published surveys and submit validated responses.",
            "Blocked in UI (Creator Access Required view) and API (HTTP 403).",
            "Missing role header safely defaults to Respondent (least privilege).",
        ],
        heading_color=TEAL,
    )
    add_table(
        s6,
        0.65,
        4.0,
        12.0,
        2.6,
        ["Protected Operation", "Creator Result", "Respondent Result"],
        [
            ["POST /api/surveys", "201 Created", "403 Forbidden"],
            ["GET /api/surveys/{draft_id} or ?status=draft", "200 OK", "403 Forbidden"],
            ["GET /api/surveys/{id}/responses", "200 OK (Results + Analytics)", "403 Forbidden"],
            ["PATCH status / DELETE survey / Demo Reset", "200 / 204 Success", "403 Forbidden"],
        ],
        [5.0, 3.5, 3.5],
    )

    # Slide 7: UI Screens & Empty States
    s7 = prs.slides.add_slide(blank)
    add_header(
        s7,
        "Core Screens & Empty State Handling",
        "Complete workflow from survey authoring to response collection and analytics",
        7,
    )
    cards = [
        (
            "1. Survey Directory",
            [
                "KPI strip (visible surveys, open count, total responses, active role).",
                "Live search & status tabs (All / Published / Draft / Closed).",
                "Dedicated 0-survey empty state with 'Create First Survey' and 'Restore Sample Surveys' CTAs.",
            ],
        ),
        (
            "2. Survey Builder",
            [
                "Supports Rating (1-5), Single Choice, Multiple Choice, and Short Text.",
                "Question reordering (Up/Down), required toggle, and 1-click sample template.",
                "Sticky live respondent preview alongside the form.",
            ],
        ),
        (
            "3. Response Collector",
            [
                "Clean mobile-friendly form with interactive 1-5 rating pills & choice cards.",
                "Optional fictional handle field + 500-char live counter on text questions.",
                "Confirmation screen showing persisted SQLite response ID.",
            ],
        ),
        (
            "4. Results & Analytics",
            [
                "Empty state when a survey has 0 submissions ('No responses collected yet').",
                "Rating distribution bars, choice percentage bars, and text feedback feed.",
                "Full submission table and 1-click CSV export.",
            ],
        ),
    ]
    positions = [(0.65, 1.45), (6.8, 1.45), (0.65, 4.15), (6.8, 4.15)]
    for (title_txt, items), (lx, ty) in zip(cards, positions):
        add_card(s7, lx, ty, 5.88, 2.45)
        add_bullets(s7, lx + 0.25, ty + 0.2, 5.4, 2.1, title_txt, items, heading_color=BLUE)

    # Slide 8: Acceptance Checks & Demo Guide
    s8 = prs.slides.add_slide(blank)
    add_header(
        s8,
        "Acceptance Verification & Local Demo",
        "All mandatory assessment gates verified via automated tests and live checks",
        8,
    )
    add_table(
        s8,
        0.65,
        1.45,
        12.0,
        3.25,
        ["Acceptance Gate", "Verification Evidence", "Status"],
        [
            ["Create short survey & collect responses", "UI + FastAPI POST /surveys & POST /responses end-to-end", "Verified"],
            ["Refresh & restart persistence", "Fresh TestClient + SQLite file readback test passes", "Verified"],
            ["Invalid input rejected (both sides)", "Client validators (Vitest) + Pydantic/service checks (Pytest 422/409)", "Verified"],
            ["Role-based access restriction", "UI role guard + backend 403 tests across all creator endpoints", "Verified"],
            ["Empty states & synthetic data only", "0-survey clear/reset test, 0-response view, email-alias rejection", "Verified"],
        ],
        [4.1, 6.2, 1.7],
    )
    add_card(s8, 0.65, 4.95, 12.0, 1.85, fill_color=SOFT_BLUE)
    add_bullets(
        s8,
        0.9,
        5.12,
        11.5,
        1.55,
        "Quick Demo Commands",
        [
            "Backend: backend\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --app-dir backend --port 8000",
            "Frontend: cd frontend && npm run dev  (open http://localhost:5173)",
            "Tests: backend\\.venv\\Scripts\\python.exe -m pytest backend\\tests -v  |  cd frontend && npm test && npm run build",
        ],
        heading_color=NAVY,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))


if __name__ == "__main__":
    target = Path(__file__).resolve().parent.parent / "presentation" / "PulseCraft_FS042.pptx"
    build_deck(target)
    print(f"Generated presentation: {target}")

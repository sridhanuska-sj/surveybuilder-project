# Implementation Notes — PulseCraft Survey Builder (FS-042)

## 1. Problem Scope & Fictional Scenario

Assessment FS-042 requires a standalone, narrow end-to-end prototype for a fictional client: **create a short survey and collect responses**, backed by persistent synthetic records, dual-side validation, role-based access restriction, and clean handling of empty states and page reloads.

To ground the prototype realistically without using any real company or personal data, PulseCraft models **Lumina Civic & Product Lab**, a fictional UX and community research studio conducting short pulse surveys (e.g., *Hybrid Studio Pulse (Q4)*, *Riverfront Pop-Up Pavilion Feedback*, and a draft *Winter Reading Nook Check-In*). All respondent identifiers are fictional handles (such as `studio-desk-04` or `visitor-108`) with zero real credentials, emails, or personal information.

---

## 2. Three-Day Execution Plan Mapping

- **Day 1 (Journey, Data Model & Seed Records):** Mapped the Creator and Respondent user journeys, defined the four-table SQLite schema (`surveys`, `questions`, `responses`, `answers`), designed the REST contract, and authored deterministic synthetic seed data in `backend/app/db.py`.
- **Day 2 (UI, API & Persistence):** Built the FastAPI backend (`schemas.py`, `services.py`, `main.py`) and React + TypeScript frontend (`SurveyList`, `SurveyBuilder`, `ResponseCollector`, `ResultsView`) wired end-to-end with SQLite persistence and live survey preview.
- **Day 3 (Validation, Reload Persistence, RBAC & Documentation):** Verified invalid input rejection on both client and server, tested browser reload and fresh-connection SQLite persistence, verified empty states (`Clear All` and 0-response surveys), and prepared documentation plus the `.pptx` presentation.

---

## 3. Architecture & Technology Choices

```text
+-----------------------------------+        HTTP / JSON         +-----------------------------------+
|  React 18 + TypeScript + Vite     |  ----------------------->  |  FastAPI + Pydantic v2            |
|  - Client Validation              |   Header: X-Workspace-Role |  - RBAC Dependency Guards         |
|  - Simulated Role Switcher        |  <-----------------------  |  - Server Schema & Answer Checks  |
|  - Directory / Builder / Results  |                            |  - Aggregated Analytics Engine    |
+-----------------------------------+                            +-----------------+-----------------+
                                                                                   |
                                                                                   v
                                                                 +-----------------------------------+
                                                                 |  SQLite 3 (pulsecraft.db)         |
                                                                 |  surveys -> questions             |
                                                                 |          -> responses -> answers  |
                                                                 +-----------------------------------+
```

- **FastAPI + SQLite 3 (Python stdlib):** Selected for strong typed validation via Pydantic v2, automatic OpenAPI documentation (`/docs`), and zero native build-toolchain friction on Windows. `PRAGMA foreign_keys = ON` guarantees referential integrity and cascading cleanup when surveys are deleted.
- **React 18 + TypeScript + Vite:** Provides fast modular UI development, strict compile-time type safety matching backend DTOs, and a responsive two-column builder with live preview.

---

## 4. Dual-Side Input Validation

Validation rules are enforced symmetrically on the frontend (`frontend/src/validation.ts`) and backend (`backend/app/schemas.py` and `backend/app/services.py`):

1. **Survey Creation Constraints:**
   - `title`: trimmed, 3–120 characters.
   - `category`: trimmed, 2–50 characters; `description`: up to 500 characters.
   - `questions`: 1–10 questions per short survey; `prompt` 3–240 characters.
   - Choice questions (`single_choice`, `multiple_choice`): 2–8 non-empty, case-insensitively unique options (max 100 characters each).
2. **Response Submission Constraints:**
   - Surveys must be in `published` status (`409 Conflict` if `draft` or `closed`).
   - `respondent_alias`: max 60 characters; rejects email-like strings (`@`) to enforce synthetic non-personal handles.
   - `rating`: integer strictly `1..5` (required if marked required).
   - `single_choice` / `multiple_choice`: every selected value must belong to the question's configured options list.
   - `short_text`: trimmed string up to 500 characters; non-empty when required.
   - Unknown or duplicate `question_id` values return structured `422 Unprocessable Entity` field errors.

---

## 5. Role-Based Access Control (Simulated Roles)

Because no real credentials are permitted, authentication is represented by a simulated workspace role (`creator` vs `respondent`) sent via the `X-Workspace-Role` header (defaulting to `respondent` if omitted):

| Action / Endpoint | `Creator` | `Respondent` |
| --- | --- | --- |
| Browse published surveys (`GET /api/surveys`) | Allowed | Allowed |
| View draft/closed surveys or filter drafts | Allowed | **Blocked (`403 Forbidden`)** |
| Create survey (`POST /api/surveys`) | Allowed | **Blocked (`403 Forbidden`)** |
| Change survey status / Delete survey | Allowed | **Blocked (`403 Forbidden`)** |
| Submit response to published survey | Allowed | Allowed |
| View individual responses & analytics | Allowed | **Blocked (`403 Forbidden`)** |
| Reset or clear demo workspace | Allowed | **Blocked (`403 Forbidden`)** |

The frontend mirrors these restrictions immediately (hiding creator-only controls and displaying an explicit *Creator Access Required* screen when switching to `Respondent` on protected views), while the backend remains the authoritative enforcement boundary.

---

## 6. Empty States & Acceptance Gate Coverage

- **Zero-Survey Empty State:** Clicking **Clear All (Empty State)** in Creator mode wipes all SQLite rows and renders a clean empty directory state with CTAs to create a first survey or restore sample data.
- **Zero-Response Empty State:** Newly created surveys and drafts display a dedicated empty state on the Results view until the first response is submitted.
- **Reload Persistence:** All surveys, questions, and responses are committed synchronously to SQLite (`backend/data/pulsecraft.db`), preserving state across browser refreshes and server restarts.

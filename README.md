# PulseCraft — Survey Builder Prototype (Assessment FS-042)

**Fictional Client:** *Lumina Civic & Product Lab* (simulated environment; synthetic records only — no real credentials or personal data).

PulseCraft is a narrow, end-to-end fullstack survey builder and response collection prototype built with **React + TypeScript + Vite** on the frontend and **FastAPI + Pydantic + SQLite** on the backend.

---

## Key Features

- **Survey Builder (`Creator` Role):** Create short surveys (1–10 questions) supporting four question types (`rating` 1–5, `single_choice`, `multiple_choice`, `short_text`), question reordering, required/optional toggles, live respondent preview, and lifecycle controls (`draft`, `published`, `closed`).
- **Response Collector (`Respondent` & `Creator` Roles):** Clean submission form for published surveys with optional fictional handles (explicitly rejecting email-like personal identifiers), per-question validation, and confirmation feedback.
- **Persistent SQLite Storage:** Relational schema (`surveys`, `questions`, `responses`, `answers`) with foreign-key cascading deletes, automatic starter seeding, and persistence across page reloads and server restarts.
- **Dual-Side Validation:** Client-side validators (`frontend/src/validation.ts`) provide immediate inline feedback; FastAPI + Pydantic v2 (`backend/app/schemas.py`, `backend/app/services.py`) independently enforce all constraints on the server (`422` / `409`).
- **Role-Based Access Control (RBAC):** Simulated `Creator` vs `Respondent` switcher in the UI backed by `X-Workspace-Role` header enforcement on every API endpoint (`403 Forbidden` for unauthorized respondent actions).
- **Analytics, CSV Export & Empty States:** Server-computed rating distributions, option counts, text feed, tabular submissions, CSV export, and dedicated empty states for both 0-survey and 0-response scenarios.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | React 18, TypeScript, Vite, Lucide Icons, Vitest + Testing Library |
| Backend API | FastAPI, Uvicorn, Pydantic v2 |
| Persistence | SQLite 3 (via Python standard library `sqlite3`) |
| Testing | `pytest` + `httpx` (`TestClient`), `vitest` + `@testing-library/react` |
| Presentation | `python-pptx` (`presentation/PulseCraft_FS042.pptx`) |

---

## Project Structure

```text
├── backend/
│   ├── app/
│   │   ├── config.py          # DB path, CORS origins, role/status constants
│   │   ├── db.py              # SQLite schema, connection manager, synthetic seed data
│   │   ├── main.py            # FastAPI routes and X-Workspace-Role RBAC dependencies
│   │   ├── schemas.py         # Pydantic models & validation rules
│   │   └── services.py        # Business logic, answer validation, analytics aggregation
│   ├── tests/
│   │   ├── conftest.py
│   │   └── test_api.py        # End-to-end API, validation, persistence & RBAC tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Navbar.tsx
│   │   │   ├── SurveyList.tsx
│   │   │   ├── SurveyBuilder.tsx
│   │   │   ├── ResponseCollector.tsx
│   │   │   └── ResultsView.tsx
│   │   ├── api.ts             # Typed fetch wrapper with role header & error parsing
│   │   ├── types.ts           # Shared TypeScript interfaces
│   │   ├── validation.ts      # Client-side validation mirroring server rules
│   │   ├── App.tsx
│   │   ├── App.test.tsx       # Frontend unit & component tests
│   │   └── index.css
│   ├── package.json
│   └── vite.config.ts
├── docs/
│   └── IMPLEMENTATION_NOTES.md
├── presentation/
│   └── PulseCraft_FS042.pptx
└── scripts/
    └── generate_deck.py
```

---

## Local Setup & Run Instructions

### 1. Start the Backend API (Port `8000`)

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\pip.exe install -r backend\requirements.txt
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

Interactive OpenAPI docs are available at `http://127.0.0.1:8000/docs`.

### 2. Start the Frontend UI (Port `5173`)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.

---

## Running Automated Tests

```powershell
# Backend tests (API, validation, SQLite persistence, RBAC, empty states)
backend\.venv\Scripts\python.exe -m pytest backend\tests -v

# Frontend unit/component tests & production build
cd frontend
npm test
npm run build
```

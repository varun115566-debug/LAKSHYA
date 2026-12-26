# LAKSHYA

**Your Goals. Your Actions. Your Progress.**

LAKSHYA (लक्ष्य / ಲಕ್ಷ್ಯ — *goal, aim, or objective*) is an AI-powered personal productivity and life-execution platform that helps users turn long-term ambitions into structured goals, daily actions, measurable progress, and consistent execution.

> **Current status:** Phase 1 — Foundation (`v0.1`) complete. Built incrementally with real Supabase Authentication, PostgreSQL schema, Row Level Security (RLS), FastAPI backend, and responsive React + Vite + Tailwind frontend.

---

## Tech Stack

- **Frontend:** React 18, Vite 6, Tailwind CSS 3, React Router 7, Lucide Icons, `@supabase/supabase-js`
- **Backend:** Python 3.11+, FastAPI, Pydantic v2, `httpx`, `PyJWT[crypto]`
- **Database & Auth:** Supabase PostgreSQL (20 normalized tables + RLS + triggers + seed data)
- **AI (Phase 5):** OpenAI API strictly through the FastAPI backend
- **Mobile & Notifications (Phase 7):** Capacitor (Android) + Firebase Cloud Messaging

---

## Project Structure

```text
LAKSHYA/
├── frontend/               # React + Vite + Tailwind web app
│   ├── src/
│   │   ├── components/     # Shared UI & navigation guards
│   │   ├── context/        # Theme & Supabase Auth contexts
│   │   ├── layouts/        # AppLayout (sidebar/bottom nav) & AuthLayout
│   │   ├── pages/          # Dashboard, Auth pages, Settings, Phase placeholders
│   │   ├── services/       # supabaseClient.js & apiClient.js
│   │   ├── styles/         # Tailwind entry stylesheet
│   │   └── utils/          # Timezone-aware date helpers
│   ├── capacitor.config.ts
│   └── .env.example
├── backend/                # FastAPI modular REST API
│   ├── app/
│   │   ├── api/v1/         # health, me (profile/preferences), categories
│   │   ├── core/           # config & RLS-forwarding Supabase REST client
│   │   ├── middleware/     # Supabase JWT verification (JWKS + HS256)
│   │   ├── repositories/   # Data access layer
│   │   ├── schemas/        # Pydantic request/response models
│   │   ├── services/       # Business logic layer
│   │   └── main.py
│   ├── tests/              # pytest suite
│   ├── requirements.txt
│   └── .env.example
├── supabase/
│   ├── migrations/         # Initial 20-table schema + RLS + triggers
│   ├── seed.sql            # 9 default categories (idempotent)
│   └── config.toml
├── mobile/android/         # Reserved for Capacitor Android project (Phase 7)
└── docs/                   # Architecture, database, API, and roadmap docs
```

---

## Quick Start (Local Development)

> **Windows PowerShell tip:** If `npm` is blocked by execution policy (`npm.ps1 cannot be loaded`), use `npm.cmd` instead.

### 1. Set Up Supabase

1. Create a free project at https://supabase.com.
2. Open **SQL Editor** in your Supabase Dashboard and run:
   - [`supabase/migrations/20261225000001_initial_schema.sql`](supabase/migrations/20261225000001_initial_schema.sql)
   - [`supabase/seed.sql`](supabase/seed.sql)
3. Go to **Project Settings → API** and copy:
   - **Project URL**
   - **anon / publishable key**
   - *(Optional)* **JWT Secret** only if your project uses legacy `HS256` signing (newer projects using `ES256`/`RS256` verify automatically via JWKS).
4. Go to **Authentication → URL Configuration** and add `http://localhost:5173/reset-password` to **Redirect URLs**.

### 2. Configure Environment Files

Copy both example files and paste your real Supabase credentials (never commit `.env` files to Git):

```powershell
# Backend
Copy-Item backend\.env.example backend\.env

# Frontend
Copy-Item frontend\.env.example frontend\.env
```

Fill in:
- `backend/.env`: `SUPABASE_URL`, `SUPABASE_ANON_KEY` (and `SUPABASE_JWT_SECRET` only if legacy `HS256`).
- `frontend/.env`: `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_BASE_URL=http://localhost:8000/api/v1`.

### 3. Run the Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- API Health: http://localhost:8000/api/v1/health
- Interactive Docs: http://localhost:8000/docs

Run backend tests:

```powershell
cd backend
pytest
```

### 4. Run the Frontend (React + Vite)

Open a second terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open http://localhost:5173, register an account, and you will land on your private LAKSHYA dashboard.

---

## Documentation

- [Architecture Overview](docs/architecture.md)
- [Database Schema & RLS](docs/database.md)
- [API Reference (Phase 1)](docs/api.md)
- [Development Roadmap](docs/development-roadmap.md)

## Security Rules

- Row Level Security (RLS) is enabled on all 20 tables.
- The FastAPI backend forwards each caller's JWT to Supabase PostgREST so PostgreSQL enforces user isolation even on server-side queries.
- Never place `SUPABASE_SERVICE_ROLE_KEY` or `OPENAI_API_KEY` in `frontend/.env`.

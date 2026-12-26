# Architecture Overview

LAKSHYA uses a clean three-tier architecture designed for security, modularity, and future Android packaging.

## Layers

1. **Frontend (`frontend/`):** React + Vite + Tailwind CSS responsive web application.
   - Talks directly to **Supabase Auth** for registration, login, session refresh, logout, and password reset.
   - Talks to the **FastAPI backend** with `Authorization: Bearer <access_token>` for all business logic and workspace API calls.
   - Never contains service-role keys or OpenAI API keys.

2. **Backend (`backend/`):** Python FastAPI REST API.
   - **Middleware (`app/middleware/auth.py`):** Verifies Supabase JWT signatures (`ES256`/`RS256` via JWKS or `HS256` via `SUPABASE_JWT_SECRET`), validates `aud="authenticated"`, expiry, and UUID `sub`.
   - **Routes (`app/api/v1/`):** Thin HTTP controllers using Pydantic schemas for input/output validation.
   - **Services (`app/services/`):** Domain and business logic (never embedded inside route handlers).
   - **Repositories (`app/repositories/`):** Supabase PostgREST data access using the caller's JWT so RLS remains active on every query.
   - **AI (`app/ai/`):** Reserved for Phase 5 OpenAI calls with mandatory user-approval workflows before modifying plans, goals, or schedules.

3. **Database & Auth (`supabase/`):** Supabase PostgreSQL with Row Level Security (RLS) enabled across all 20 tables, `updated_at` triggers, and an `on_auth_user_created` trigger that automatically provisions `profiles` and `user_preferences`.

## Security Boundaries

- **Data Isolation:** Every user-owned row is scoped to `user_id = auth.uid()` (or `id = auth.uid()` on `profiles`).
- **Default Categories:** Marked `is_default = TRUE` and `user_id IS NULL`. Readable by all users; protected from edit/delete by both RLS and backend service checks.
- **Credentials:** Stored strictly in untracked `.env` files.

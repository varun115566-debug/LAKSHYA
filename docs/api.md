# API Reference — Phase 1 (`v0.1`)

Base URL (local): `http://localhost:8000/api/v1`

Interactive OpenAPI docs: `http://localhost:8000/docs`

Protected endpoints require header:
`Authorization: Bearer <supabase_access_token>`

## Endpoints

### `GET /health`
Public health check returning service version and boolean configuration flags (`supabase_configured`, `openai_configured`). Never exposes secret values.

### `GET /me` *(Protected)*
Returns the authenticated user's `profile`, `preferences`, and real workspace `counts` (`categories`, `goals`, `tasks`).

### `PATCH /me/profile` *(Protected)*
Updates any subset of `full_name`, `avatar_url`, `timezone` (validated IANA timezone), and `bio`.

### `PATCH /me/preferences` *(Protected)*
Updates any subset of `theme`, `week_starts_on`, `daily_plan_reminder_time`, `weekly_review_day`, `weekly_review_time`, `email_notifications`, `push_notifications`, `in_app_notifications`, `ai_suggestions_enabled`, and `onboarding_completed`.

### `GET /categories` *(Protected)*
Returns all 9 default categories plus the signed-in user's custom categories.

### `POST /categories` *(Protected)*
Creates a custom category scoped to the authenticated user (`name`, `color` hex, `icon`). Generates a unique slug automatically.

### `DELETE /categories/{category_id}` *(Protected)*
Deletes a custom category owned by the authenticated user. Returns `403` for default categories or categories owned by another user.

---

## Tasks (Phase 2 — `v0.2`)

### `GET /tasks` *(Protected)*
Query params:
- `view`: `today` | `upcoming` | `overdue` | `completed` | `all` (default: `all`, computed in the user's saved IANA timezone)
- `category_id`: optional UUID filter
- `priority`: optional `high` | `medium` | `low`
- `search`: optional text search over title and description

Returns `{ tasks, counts, timezone }` where `counts` includes `today`, `upcoming`, `overdue`, `completed`, `all`, `pending`, `in_progress`, and `completion_pct`.

### `GET /tasks/{task_id}` *(Protected)*
Returns a single task owned by the authenticated user (`404` otherwise).

### `POST /tasks` *(Protected)*
Creates a manual task (`title`, `description`, `category_id`, `priority`, `status`, `due_at`, `estimated_minutes`). Automatically sets `completed_at` if created as `completed`.

### `PATCH /tasks/{task_id}` *(Protected)*
Partially updates task fields. Automatically sets or clears `completed_at` when status transitions to/from `completed`. Nullable fields (`due_at`, `category_id`, `estimated_minutes`) can be cleared by sending `null`.

### `DELETE /tasks/{task_id}` *(Protected)*
Deletes a task owned by the authenticated user (`204 No Content`).

---

## Goals & 9×9 Mandala Life Charts (Phase 3 — `v0.3`)

### Goals (`/goals`)
- `GET /goals` *(optional `status`, `category_id` filters)* — returns `{ goals, overall_progress_pct, active_count, completed_count, paused_count }`.
- `GET /goals/{goal_id}` — returns a single goal with its linked `chart_id`.
- `POST /goals` — creates a goal and automatically initializes its individual 9×9 Mandala chart.
- `PATCH /goals/{goal_id}` — updates goal details/status (`active`, `paused`, `completed`, `archived`) and syncs its chart title.
- `DELETE /goals/{goal_id}` — deletes a goal (cascades to its individual chart, subgoals, and actions).

### 9×9 Mandala Charts (`/charts`)
- `GET /charts/master` — fetches or auto-creates the user's single Master Life Chart (`goal_id = NULL`).
- `GET /charts/goal/{goal_id}` — fetches or auto-creates the individual 9×9 chart for a goal.
- `PATCH /charts/{chart_id}` — updates the main goal center label, title, or description.
- `PUT /charts/{chart_id}/subgoals/{position}` (`position`: `1..8`) — creates or updates a supporting goal and recalculates rollups.
- `DELETE /charts/subgoals/{subgoal_id}` — deletes a supporting goal (and its actions) and recalculates rollups.
- `PUT /charts/subgoals/{subgoal_id}/actions/{position}` (`position`: `1..8`) — creates or updates an action step, recalculating both supporting goal progress and main goal progress automatically.
- `DELETE /charts/actions/{action_id}` — deletes an action and recalculates rollups.
- `POST /charts/actions/{action_id}/create-task` — creates a real task linked to the action (`goal_action_id`, `goal_id`, `category_id`, `source = 'goal_action'`).

---

## Recurrence, Analytics & Notes (Phase 4 — `v0.4`)

### Recurrence & Habits (`/recurrence`)
- `GET /recurrence` — lists recurring tasks, auto-generates the active 13-day occurrence window, and returns per-habit consistency (`future`, `skipped`, and `cancelled` occurrences excluded).
- `POST /recurrence` — attaches a daily or weekly `recurrence_rule` to a task.
- `PATCH /recurrence/rules/{rule_id}` — pause, resume, stop, or edit a recurrence rule.
- `PATCH /recurrence/occurrences/{occurrence_id}` — updates a single occurrence (`completed`, `missed`, `skipped`, `pending`, rescheduled date) without marking the parent task completed; recalculates linked `goal_action` → `goal_subgoal` → `goal` progress and records a snapshot in `goal_progress_history`.

### Notes & Ideas (`/notes`)
- `GET /notes`, `POST /notes`, `PATCH /notes/{note_id}`, `DELETE /notes/{note_id}`
- `POST /notes/{note_id}/convert-to-task` — creates a task from a note and stores `converted_task_id`.
- `POST /notes/{note_id}/convert-to-goal` — creates a goal + individual 9×9 chart from an idea and stores `converted_goal_id`.

### Analytics (`/analytics`)
- `GET /analytics/summary` — returns live daily/weekly/monthly task completion, 7-day trend, goal progress breakdown, recurring habit consistency %, and recent `goal_progress_history` points.

---

## AI Features & Approval Workflows (Phase 5 — `v0.5`)

All OpenAI calls run exclusively inside FastAPI (`OPENAI_API_KEY` stays in `backend/.env`). Returns `503` if the key is not configured yet.

- `GET /ai/status` — `{ openai_configured, model }` (never exposes secret values).
- `GET /ai/daily-plan` — fetches today's (or `?plan_date=`) daily plan and items.
- `POST /ai/daily-plan/generate` — analyzes real workload and saves a **`draft`** plan (`approval_status = 'pending'`).
- `PUT /ai/daily-plan/{plan_id}/draft` — saves user edits/reordering (remains `draft`).
- `POST /ai/daily-plan/{plan_id}/approve` — explicitly approves the plan and publishes it to the Dashboard.
- `POST /ai/parse-task` — parses natural language into a preview draft (does **not** auto-create a task).
- `POST /ai/goal-breakdown` — returns 8 suggested pillars + starter actions (preview only).
- `GET /ai/accountability` — lists past missed-task check-ins and recovery plans.
- `POST /ai/accountability/check-in` — logs a missed-task reason and creates a `proposed` non-judgmental recovery plan.
- `POST /ai/recovery/{recovery_id}/decide` — user explicitly approves or declines (`approved` | `rejected`) a recovery plan.
- `POST /ai/assistant` — on-demand productivity coach query using real user context.

---

## Calendar, Reminders & Notifications (Phase 6 — `v0.6`)

- `GET /calendar/events?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD` — aggregates tasks, recurring occurrences, and reminders into a timezone-aware timeline.
- `GET /calendar/reminders`, `POST /calendar/reminders`, `DELETE /calendar/reminders/{id}` — manage reminders (`upcoming_task`, `due`, `overdue`, `recurring_action`, `daily_plan`, `weekly_review`).
- `POST /calendar/reminders/dispatch` — promotes due scheduled reminders into `notification_logs`.
- `GET /calendar/notifications`, `POST /calendar/notifications/{id}/read` — view and mark in-app notifications read.
- `POST /calendar/device-tokens` — register Firebase Cloud Messaging (FCM) device tokens (ready for Phase 7 push notifications).

### Free Web Push & Smart Daily Focus Notifications
- `GET /notifications/push/config` — returns `{ configured, vapid_public_key }` (public key only; never exposes private keys).
- `POST /notifications/push/test` *(Protected)* — sends an immediate push notification to the signed-in user featuring their highest-priority shortest-deadline task.
- `POST /notifications/cron/dispatch` *(Header: `X-Cron-Secret`)* — checks all users with `push_notifications = true`, sends one daily focus push per user at their chosen `daily_plan_reminder_time` (in their own timezone), and dispatches any due `reminders`.

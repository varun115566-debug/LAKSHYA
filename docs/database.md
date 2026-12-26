# Database Schema Documentation

The initial migration ([`supabase/migrations/20261225000001_initial_schema.sql`](../supabase/migrations/20261225000001_initial_schema.sql)) creates all 20 normalized PostgreSQL tables up front with UUID primary keys, `created_at` / `updated_at` UTC timestamps, foreign keys, check constraints, indexes, and Row Level Security (RLS).

## Tables

| # | Table | Purpose |
|---|-------|---------|
| 1 | `profiles` | User identity details, IANA timezone, bio |
| 2 | `user_preferences` | Theme, week start, notification & reminder settings, AI toggle |
| 3 | `categories` | 9 seeded global defaults + user-defined custom categories |
| 4 | `goals` | Long-term goals linked to categories and dates |
| 5 | `goal_charts` | Master Life Chart (1/user) & Individual 9×9 Goal Charts (1/goal) |
| 6 | `goal_subgoals` | 8 supporting goals per chart (`position` 1–8) |
| 7 | `goal_actions` | 8 actionable steps per supporting goal (64 total per chart) |
| 8 | `recurrence_rules` | Daily/weekly recurrence definitions decoupled from occurrences |
| 9 | `tasks` | One-time or recurring tasks (optionally linked to goal actions) |
| 10 | `task_occurrences` | Individual scheduled executions (`pending`, `completed`, `missed`, etc.) |
| 11 | `ai_interactions` | Audit log of AI prompts, outputs, and user approval state |
| 12 | `daily_plans` | Daily plans (`draft` → `approved` → `archived`) |
| 13 | `daily_plan_items` | Ordered items inside a daily plan |
| 14 | `reminders` | Scheduled reminder definitions |
| 15 | `notification_logs` | Delivery/read audit trail for notifications |
| 16 | `device_tokens` | FCM tokens for future push notifications |
| 17 | `accountability_logs` | Missed-task reasons and non-judgmental AI recommendations |
| 18 | `recovery_plans` | Proposed recovery adjustments requiring approval |
| 19 | `notes` | Personal notes and ideas convertible to tasks or goals |
| 20 | `goal_progress_history` | Time-series snapshots for progress analytics |

## Default Seed Data

[`supabase/seed.sql`](../supabase/seed.sql) inserts the 9 default categories idempotently:
`Career`, `Education`, `Fitness`, `Health`, `Business`, `Finance`, `Personal`, `Relationships`, `Lifestyle`.

## Automatic Signup Trigger

`public.handle_new_user()` runs on `AFTER INSERT ON auth.users` to automatically create matching `profiles` and `user_preferences` rows.

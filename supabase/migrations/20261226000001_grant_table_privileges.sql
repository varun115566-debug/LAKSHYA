-- LAKSHYA Migration: Grant explicit PostgreSQL table privileges to authenticated & service_role.
-- Note: Row Level Security (RLS) remains enabled on all 20 tables and strictly isolates
-- every user's rows via auth.uid(). GRANTs only allow PostgreSQL to reach the RLS policies.

GRANT USAGE ON SCHEMA public TO authenticated, service_role;

GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE
  public.profiles,
  public.user_preferences,
  public.categories,
  public.goals,
  public.goal_charts,
  public.goal_subgoals,
  public.goal_actions,
  public.recurrence_rules,
  public.tasks,
  public.task_occurrences,
  public.ai_interactions,
  public.daily_plans,
  public.daily_plan_items,
  public.reminders,
  public.notification_logs,
  public.device_tokens,
  public.accountability_logs,
  public.recovery_plans,
  public.notes,
  public.goal_progress_history
TO authenticated;

GRANT ALL PRIVILEGES ON TABLE
  public.profiles,
  public.user_preferences,
  public.categories,
  public.goals,
  public.goal_charts,
  public.goal_subgoals,
  public.goal_actions,
  public.recurrence_rules,
  public.tasks,
  public.task_occurrences,
  public.ai_interactions,
  public.daily_plans,
  public.daily_plan_items,
  public.reminders,
  public.notification_logs,
  public.device_tokens,
  public.accountability_logs,
  public.recovery_plans,
  public.notes,
  public.goal_progress_history
TO service_role;

-- Ensure future tables created in public also grant standard privileges to authenticated
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO authenticated;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT ALL PRIVILEGES ON TABLES TO service_role;

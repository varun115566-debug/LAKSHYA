"""Analytics & reporting service powered exclusively by real Supabase data (Phase 4)."""

from datetime import datetime, timedelta, timezone
from typing import Dict, List
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException

from app.core.database import SupabaseRequestError
from app.repositories.chart_repository import ChartRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.recurrence_repository import RecurrenceRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.schemas.analytics import (
    AnalyticsSummaryResponse,
    DailyCompletionPoint,
    GoalProgressSummaryItem,
    HabitConsistencyItem,
    ProgressHistoryPoint,
)
from app.services.recurrence_service import compute_occurrence_progress


def _safe_tz(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def _parse_dt(val) -> datetime | None:
    if not val:
        return None
    text = str(val).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


class AnalyticsService:
    def __init__(
        self,
        user_repo: UserRepository,
        task_repo: TaskRepository,
        goal_repo: GoalRepository,
        chart_repo: ChartRepository,
        rec_repo: RecurrenceRepository,
    ):
        self._user_repo = user_repo
        self._task_repo = task_repo
        self._goal_repo = goal_repo
        self._chart_repo = chart_repo
        self._rec_repo = rec_repo

    async def get_summary(self, user_id: str) -> AnalyticsSummaryResponse:
        try:
            profile = await self._user_repo.get_profile(user_id)
            tz_name = str((profile or {}).get("timezone") or "UTC")
            tz = _safe_tz(tz_name)
            today_local = datetime.now(timezone.utc).astimezone(tz).date()

            tasks = await self._task_repo.list_all_for_user(user_id)
            goals = await self._goal_repo.list_for_user(user_id)
            charts = await self._chart_repo.list_charts_for_user(user_id)
            rules = await self._rec_repo.list_rules(user_id)
            occs = await self._rec_repo.list_occurrences(user_id)
            history_rows = await self._rec_repo.list_progress_history(user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to load analytics: {exc.message}") from exc

        # Task completion across Today / 7 days / 30 days
        def _window_stats(days: int):
            start = today_local - timedelta(days=days - 1)
            total = 0
            completed = 0
            for t in tasks:
                if t.get("status") == "cancelled":
                    continue
                due_dt = _parse_dt(t.get("due_at"))
                if not due_dt:
                    continue
                d = due_dt.astimezone(tz).date()
                if start <= d <= today_local:
                    total += 1
                    if t.get("status") == "completed":
                        completed += 1
            pct = round((completed / total) * 100.0, 1) if total > 0 else 0.0
            return completed, total, pct

        today_c, today_t, today_pct = _window_stats(1)
        week_c, week_t, week_pct = _window_stats(7)
        month_c, month_t, month_pct = _window_stats(30)

        # 7-day trend series
        trend: List[DailyCompletionPoint] = []
        for offset in range(6, -1, -1):
            day = today_local - timedelta(days=offset)
            day_total = 0
            day_done = 0
            for t in tasks:
                if t.get("status") == "cancelled":
                    continue
                due_dt = _parse_dt(t.get("due_at"))
                if due_dt and due_dt.astimezone(tz).date() == day:
                    day_total += 1
                    if t.get("status") == "completed":
                        day_done += 1
            trend.append(
                DailyCompletionPoint(
                    date=day,
                    completed=day_done,
                    total_due=day_total,
                    completion_pct=round((day_done / day_total) * 100.0, 1) if day_total > 0 else 0.0,
                )
            )

        # Goals summary
        non_archived_goals = [g for g in goals if g.get("status") != "archived"]
        overall_goal_pct = (
            round(
                sum(float(g.get("progress_pct") or 0.0) for g in non_archived_goals)
                / len(non_archived_goals),
                2,
            )
            if non_archived_goals
            else 0.0
        )

        goal_chart_map = {
            str(c["goal_id"]): str(c["id"])
            for c in charts
            if c.get("chart_type") == "individual" and c.get("goal_id")
        }
        goal_items: List[GoalProgressSummaryItem] = []
        for g in non_archived_goals:
            cid = goal_chart_map.get(str(g["id"]))
            sg_count = 0
            if cid:
                # Avoid N+1 on empty charts when not needed; only count for real goals
                sgs = await self._chart_repo.list_subgoals(cid, user_id)
                sg_count = len(sgs)
            goal_items.append(
                GoalProgressSummaryItem(
                    id=g["id"],
                    title=g["title"],
                    status=g["status"],
                    progress_pct=float(g.get("progress_pct") or 0.0),
                    subgoals_count=sg_count,
                )
            )

        # Recurring habit consistency
        rule_map = {str(r["id"]): r for r in rules}
        occs_by_task: Dict[str, List[dict]] = {}
        for o in occs:
            occs_by_task.setdefault(str(o["task_id"]), []).append(o)

        habits: List[HabitConsistencyItem] = []
        total_occ_done = 0
        total_occ_eligible = 0
        for t in tasks:
            rid = str(t.get("recurrence_rule_id") or "")
            if not rid or rid not in rule_map:
                continue
            c, m, elig, pct = compute_occurrence_progress(
                occs_by_task.get(str(t["id"]), []), today_local
            )
            total_occ_done += c
            total_occ_eligible += elig
            habits.append(
                HabitConsistencyItem(
                    task_id=t["id"],
                    title=t["title"],
                    frequency=rule_map[rid]["frequency"],
                    completed=c,
                    missed=m,
                    eligible_total=elig,
                    consistency_pct=pct,
                )
            )

        recurring_pct = (
            round((total_occ_done / total_occ_eligible) * 100.0, 1)
            if total_occ_eligible > 0
            else 0.0
        )

        history_points = [
            ProgressHistoryPoint(
                recorded_date=h["recorded_date"],
                progress_pct=float(h.get("progress_pct") or 0.0),
                completed_occurrences=int(h.get("completed_occurrences") or 0),
                total_occurrences=int(h.get("total_occurrences") or 0),
                goal_id=h.get("goal_id"),
            )
            for h in history_rows[-30:]
        ]

        return AnalyticsSummaryResponse(
            timezone=tz_name,
            today_completed=today_c,
            today_total=today_t,
            today_pct=today_pct,
            week_completed=week_c,
            week_total=week_t,
            week_pct=week_pct,
            month_completed=month_c,
            month_total=month_t,
            month_pct=month_pct,
            recurring_consistency_pct=recurring_pct,
            overall_goal_progress_pct=overall_goal_pct,
            daily_trend=trend,
            goal_progress=goal_items,
            habits=habits,
            progress_history=history_points,
        )

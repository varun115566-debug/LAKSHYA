"""Recurrence engine & automatic occurrence-based progress rollups (Phase 4).

Key invariants:
- Recurring action definitions (`recurrence_rules`) stay strictly separate from `task_occurrences`.
- Completing one occurrence NEVER marks the parent recurring task as completed.
- Future occurrences (`scheduled_date > today_local`) are NEVER counted as missed or completed.
- Updating an occurrence linked to a `goal_action` recalculates action -> subgoal -> goal
  progress and logs a snapshot to `goal_progress_history`.
"""

from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException, status

from app.core.database import SupabaseRequestError
from app.repositories.chart_repository import ChartRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.recurrence_repository import RecurrenceRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.schemas.recurrence import (
    OccurrenceUpdateRequest,
    RecurrenceCreateRequest,
    RecurrenceRuleResponse,
    RecurrenceUpdateRequest,
    RecurringTaskSummary,
    TaskOccurrenceResponse,
)
from app.services.chart_service import compute_chart_progress

EXCLUDED_FROM_DENOMINATOR = {"cancelled", "skipped"}


def _safe_tz(tz_name: Optional[str]) -> ZoneInfo:
    if not tz_name:
        return ZoneInfo("UTC")
    try:
        return ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def _to_date(value: Any) -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    return date.fromisoformat(str(value)[:10])


def generate_scheduled_dates(
    frequency: str,
    interval_value: int,
    days_of_week: List[int],
    start_date: date,
    window_start: date,
    window_end: date,
    end_date: Optional[date] = None,
) -> List[date]:
    """Generate scheduled occurrence dates inside [window_start, window_end].

    days_of_week uses 0=Sun..6=Sat matching the PostgreSQL schema comment.
    """
    effective_start = max(start_date, window_start)
    effective_end = min(window_end, end_date) if end_date else window_end
    if effective_end < effective_start:
        return []

    dates: List[date] = []
    if frequency == "daily":
        delta_days = (effective_start - start_date).days
        rem = delta_days % interval_value
        current = effective_start if rem == 0 else effective_start + timedelta(days=interval_value - rem)
        while current <= effective_end:
            dates.append(current)
            current += timedelta(days=interval_value)
    elif frequency == "weekly":
        # Convert Python weekday() (Mon=0..Sun=6) to schema convention (Sun=0..Sat=6)
        allowed = set(days_of_week) if days_of_week else {(start_date.weekday() + 1) % 7}
        current = effective_start
        while current <= effective_end:
            week_index = (current - start_date).days // 7
            schema_dow = (current.weekday() + 1) % 7
            if week_index >= 0 and week_index % interval_value == 0 and schema_dow in allowed:
                dates.append(current)
            current += timedelta(days=1)

    return dates


def compute_occurrence_progress(
    occurrences: List[Dict[str, Any]],
    today_local: date,
) -> Tuple[int, int, int, float]:
    """Compute (completed, missed, eligible_total, pct) excluding future/cancelled/skipped."""
    completed = 0
    missed = 0
    eligible = 0

    for occ in occurrences:
        sched = _to_date(occ["scheduled_date"])
        st = occ.get("status", "pending")
        if st in EXCLUDED_FROM_DENOMINATOR:
            continue
        # Do NOT count future scheduled occurrences as missed or completed
        if sched > today_local and st != "completed":
            continue
        eligible += 1
        if st == "completed":
            completed += 1
        elif st == "missed":
            missed += 1

    pct = round((completed / eligible) * 100.0, 2) if eligible > 0 else 0.0
    return completed, missed, eligible, pct


class RecurrenceService:
    def __init__(
        self,
        rec_repo: RecurrenceRepository,
        task_repo: TaskRepository,
        chart_repo: ChartRepository,
        goal_repo: GoalRepository,
        user_repo: UserRepository,
    ):
        self._rec_repo = rec_repo
        self._task_repo = task_repo
        self._chart_repo = chart_repo
        self._goal_repo = goal_repo
        self._user_repo = user_repo

    async def _get_today_local(self, user_id: str) -> date:
        profile = await self._user_repo.get_profile(user_id)
        tz = _safe_tz((profile or {}).get("timezone"))
        return datetime.now(timezone.utc).astimezone(tz).date()

    async def _ensure_occurrences_window(
        self,
        user_id: str,
        task: Dict[str, Any],
        rule: Dict[str, Any],
        today_local: date,
        existing_occurrences: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        if rule.get("status") != "active":
            return existing_occurrences

        rule_start = _to_date(rule["start_date"])
        rule_end = _to_date(rule["end_date"]) if rule.get("end_date") else None
        window_start = max(rule_start, today_local - timedelta(days=6))
        window_end = today_local + timedelta(days=6)

        target_dates = generate_scheduled_dates(
            frequency=rule["frequency"],
            interval_value=int(rule.get("interval_value") or 1),
            days_of_week=list(rule.get("days_of_week") or []),
            start_date=rule_start,
            window_start=window_start,
            window_end=window_end,
            end_date=rule_end,
        )
        existing_dates = {_to_date(o["scheduled_date"]) for o in existing_occurrences}

        created_any = False
        for d in target_dates:
            if d in existing_dates:
                continue
            try:
                created = await self._rec_repo.create_occurrence(
                    {
                        "user_id": user_id,
                        "task_id": task["id"],
                        "goal_action_id": task.get("goal_action_id"),
                        "scheduled_date": d.isoformat(),
                        "status": "pending",
                        "notes": "",
                    }
                )
                existing_occurrences.append(created)
                created_any = True
            except SupabaseRequestError as exc:
                # Ignore duplicate race condition from concurrent requests
                if exc.status_code != 409:
                    raise

        if created_any:
            existing_occurrences.sort(key=lambda o: str(o["scheduled_date"]), reverse=True)
        return existing_occurrences

    async def recalculate_action_progress(
        self,
        user_id: str,
        goal_action_id: str,
        today_local: date,
    ) -> None:
        action = await self._chart_repo.get_action_by_id(goal_action_id, user_id)
        if not action:
            return

        occs = await self._rec_repo.list_occurrences(user_id, goal_action_id=goal_action_id)
        completed, _missed, eligible, action_pct = compute_occurrence_progress(occs, today_local)

        if occs:
            await self._chart_repo.update_action(
                goal_action_id,
                user_id,
                {"progress_pct": action_pct},
            )

        subgoal_id = str(action["subgoal_id"])
        subgoal = await self._chart_repo.get_subgoal_by_id(subgoal_id, user_id)
        if not subgoal:
            return

        sub_actions = await self._chart_repo.list_actions_for_subgoal(subgoal_id, user_id)
        sub_action_ids = [str(a["id"]) for a in sub_actions]
        sub_occs = await self._rec_repo.list_occurrences_for_actions(sub_action_ids, user_id)

        if sub_occs:
            sub_completed, _sub_missed, sub_eligible, sub_pct = compute_occurrence_progress(
                sub_occs, today_local
            )
        else:
            sub_completed = sum(1 for a in sub_actions if a.get("is_completed"))
            sub_eligible = len(sub_actions)
            sub_pct = (
                round((sub_completed / sub_eligible) * 100.0, 2)
                if sub_eligible > 0
                else 0.0
            )

        await self._chart_repo.update_subgoal(
            subgoal_id,
            user_id,
            {"progress_pct": sub_pct},
        )

        chart_id = str(subgoal["chart_id"])
        chart = await self._chart_repo.get_chart_by_id(chart_id, user_id)
        if chart and chart.get("chart_type") == "individual" and chart.get("goal_id"):
            all_subgoals = await self._chart_repo.list_subgoals(chart_id, user_id)
            goal_pct = compute_chart_progress(all_subgoals)
            goal_id = str(chart["goal_id"])
            await self._goal_repo.update(goal_id, user_id, {"progress_pct": goal_pct})
            await self._rec_repo.record_progress_history(
                {
                    "user_id": user_id,
                    "goal_id": goal_id,
                    "subgoal_id": subgoal_id,
                    "recorded_date": today_local.isoformat(),
                    "progress_pct": goal_pct,
                    "completed_occurrences": sub_completed if sub_occs else completed,
                    "total_occurrences": sub_eligible if sub_occs else eligible,
                }
            )
        else:
            await self._rec_repo.record_progress_history(
                {
                    "user_id": user_id,
                    "goal_id": None,
                    "subgoal_id": subgoal_id,
                    "recorded_date": today_local.isoformat(),
                    "progress_pct": sub_pct,
                    "completed_occurrences": sub_completed,
                    "total_occurrences": sub_eligible,
                }
            )

    async def list_recurring_tasks(self, user_id: str) -> List[RecurringTaskSummary]:
        try:
            today_local = await self._get_today_local(user_id)
            rules = await self._rec_repo.list_rules(user_id)
            tasks = await self._task_repo.list_all_for_user(user_id)
            all_occs = await self._rec_repo.list_occurrences(user_id)

            rule_map = {str(r["id"]): r for r in rules}
            occs_by_task: Dict[str, List[Dict[str, Any]]] = {}
            for occ in all_occs:
                occs_by_task.setdefault(str(occ["task_id"]), []).append(occ)

            summaries: List[RecurringTaskSummary] = []
            for task in tasks:
                rid = str(task.get("recurrence_rule_id") or "")
                if not rid or rid not in rule_map:
                    continue
                rule = rule_map[rid]
                task_occs = await self._ensure_occurrences_window(
                    user_id,
                    task,
                    rule,
                    today_local,
                    list(occs_by_task.get(str(task["id"]), [])),
                )
                completed, missed, _eligible, consistency = compute_occurrence_progress(
                    task_occs, today_local
                )
                pending_count = sum(1 for o in task_occs if o.get("status") == "pending")

                summaries.append(
                    RecurringTaskSummary(
                        task_id=task["id"],
                        task_title=task["title"],
                        goal_id=task.get("goal_id"),
                        goal_action_id=task.get("goal_action_id"),
                        category_id=task.get("category_id"),
                        rule=RecurrenceRuleResponse(**rule),
                        completed_count=completed,
                        missed_count=missed,
                        pending_count=pending_count,
                        consistency_pct=consistency,
                        occurrences=[
                            TaskOccurrenceResponse(**o, task_title=task["title"])
                            for o in task_occs
                        ],
                    )
                )
            return summaries
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to load recurring tasks: {exc.message}",
            ) from exc

    async def create_recurrence(
        self,
        user_id: str,
        payload: RecurrenceCreateRequest,
    ) -> RecurringTaskSummary:
        task_id = str(payload.task_id)
        try:
            task = await self._task_repo.get_by_id(task_id, user_id)
            if not task:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")
            if task.get("recurrence_rule_id"):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="This task already has a recurrence rule.",
                )

            rule = await self._rec_repo.create_rule(
                {
                    "user_id": user_id,
                    "frequency": payload.frequency,
                    "interval_value": payload.interval_value,
                    "days_of_week": payload.days_of_week,
                    "start_date": payload.start_date.isoformat(),
                    "end_date": payload.end_date.isoformat() if payload.end_date else None,
                    "status": "active",
                }
            )
            updated_task = await self._task_repo.update(
                task_id,
                user_id,
                {"recurrence_rule_id": rule["id"], "is_recurring": True},
            )
            today_local = await self._get_today_local(user_id)
            occs = await self._ensure_occurrences_window(
                user_id,
                updated_task or task,
                rule,
                today_local,
                [],
            )
            completed, missed, _eligible, consistency = compute_occurrence_progress(occs, today_local)
            pending_count = sum(1 for o in occs if o.get("status") == "pending")

            return RecurringTaskSummary(
                task_id=task["id"],
                task_title=task["title"],
                goal_id=task.get("goal_id"),
                goal_action_id=task.get("goal_action_id"),
                category_id=task.get("category_id"),
                rule=RecurrenceRuleResponse(**rule),
                completed_count=completed,
                missed_count=missed,
                pending_count=pending_count,
                consistency_pct=consistency,
                occurrences=[TaskOccurrenceResponse(**o, task_title=task["title"]) for o in occs],
            )
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to create recurrence rule: {exc.message}",
            ) from exc

    async def update_recurrence_rule(
        self,
        user_id: str,
        rule_id: str,
        payload: RecurrenceUpdateRequest,
    ) -> RecurrenceRuleResponse:
        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide at least one recurrence field to update.",
            )
        try:
            existing = await self._rec_repo.get_rule(rule_id, user_id)
            if not existing:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Recurrence rule not found.",
                )
            if "end_date" in updates:
                end_val = updates["end_date"]
                if end_val and end_val < _to_date(existing["start_date"]):
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                        detail="end_date must be on or after start_date.",
                    )
                updates["end_date"] = end_val.isoformat() if end_val else None

            if updates.get("status") == "paused":
                updates["paused_at"] = datetime.now(timezone.utc).isoformat()
            elif updates.get("status") == "active":
                updates["paused_at"] = None

            updated = await self._rec_repo.update_rule(rule_id, user_id, updates)
            return RecurrenceRuleResponse(**updated)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to update recurrence rule: {exc.message}",
            ) from exc

    async def update_occurrence(
        self,
        user_id: str,
        occurrence_id: str,
        payload: OccurrenceUpdateRequest,
    ) -> TaskOccurrenceResponse:
        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide at least one occurrence field to update.",
            )
        try:
            existing = await self._rec_repo.get_occurrence(occurrence_id, user_id)
            if not existing:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Task occurrence not found.",
                )
            if "scheduled_date" in updates and updates["scheduled_date"]:
                updates["scheduled_date"] = updates["scheduled_date"].isoformat()
            if "status" in updates:
                if updates["status"] == "completed" and existing.get("status") != "completed":
                    updates["completed_at"] = datetime.now(timezone.utc).isoformat()
                elif updates["status"] != "completed":
                    updates["completed_at"] = None

            updated = await self._rec_repo.update_occurrence(occurrence_id, user_id, updates)
            if updated and updated.get("goal_action_id"):
                today_local = await self._get_today_local(user_id)
                await self.recalculate_action_progress(
                    user_id,
                    str(updated["goal_action_id"]),
                    today_local,
                )
            return TaskOccurrenceResponse(**updated)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to update occurrence: {exc.message}",
            ) from exc

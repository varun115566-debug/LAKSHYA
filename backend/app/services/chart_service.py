"""Business logic for the 9×9 Mandala Life Chart system (Phase 3).

Data model invariant:
- 1 chart center record (goal_charts)
- Up to 8 supporting goals (goal_subgoals, position 1..8)
- Up to 8 actions per supporting goal (goal_actions, position 1..8)
= Up to 73 unique records rendered across 81 visual chart cells.
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional

from fastapi import HTTPException, status

from app.core.database import SupabaseRequestError
from app.repositories.category_repository import CategoryRepository
from app.repositories.chart_repository import ChartRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.task_repository import TaskRepository
from app.schemas.chart import (
    ActionUpsertRequest,
    ChartCenterUpdateRequest,
    CreateTaskFromActionRequest,
    GoalActionResponse,
    GoalChartResponse,
    GoalSubgoalResponse,
    SubgoalUpsertRequest,
)
from app.schemas.task import TaskResponse


def compute_subgoal_progress(actions: List[Dict], subgoal_status: str = "active") -> float:
    """Supporting goal progress: completed / total actions × 100 (or status-based if empty)."""
    if not actions:
        return 100.0 if subgoal_status == "completed" else 0.0
    total = sum(float(a.get("progress_pct") or (100.0 if a.get("is_completed") else 0.0)) for a in actions)
    return round(total / len(actions), 2)


def compute_chart_progress(subgoals: List[Dict]) -> float:
    """Main goal progress: average of the 8 supporting goals (empty slots count as 0%)."""
    if not subgoals:
        return 0.0
    total = sum(float(s.get("progress_pct") or 0.0) for s in subgoals)
    return round(total / 8.0, 2)


class ChartService:
    def __init__(
        self,
        chart_repo: ChartRepository,
        goal_repo: GoalRepository,
        category_repo: CategoryRepository,
        task_repo: TaskRepository,
    ):
        self._chart_repo = chart_repo
        self._goal_repo = goal_repo
        self._category_repo = category_repo
        self._task_repo = task_repo

    async def _validate_category_access(self, user_id: str, category_id: Optional[str]) -> None:
        if not category_id:
            return
        cat = await self._category_repo.get_by_id(category_id)
        if not cat:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected category was not found.",
            )
        if not cat.get("is_default") and str(cat.get("user_id")) != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot assign another user's category.",
            )

    async def _hydrate_chart(self, chart_row: Dict, user_id: str) -> GoalChartResponse:
        chart_id = str(chart_row["id"])
        subgoal_rows = await self._chart_repo.list_subgoals(chart_id, user_id)
        subgoal_ids = [str(s["id"]) for s in subgoal_rows]
        action_rows = await self._chart_repo.list_actions_for_subgoals(subgoal_ids, user_id)
        action_ids = [str(a["id"]) for a in action_rows]
        linked_tasks = await self._chart_repo.list_linked_tasks_for_actions(action_ids, user_id)

        task_counts: Dict[str, int] = {}
        for t in linked_tasks:
            aid = str(t.get("goal_action_id") or "")
            if aid:
                task_counts[aid] = task_counts.get(aid, 0) + 1

        actions_by_subgoal: Dict[str, List[GoalActionResponse]] = {}
        for a in action_rows:
            sid = str(a["subgoal_id"])
            actions_by_subgoal.setdefault(sid, []).append(
                GoalActionResponse(
                    **a,
                    linked_task_count=task_counts.get(str(a["id"]), 0),
                )
            )

        subgoals: List[GoalSubgoalResponse] = []
        for s in subgoal_rows:
            sid = str(s["id"])
            subgoals.append(
                GoalSubgoalResponse(
                    **s,
                    actions=actions_by_subgoal.get(sid, []),
                )
            )

        progress_pct = compute_chart_progress(subgoal_rows)
        unique_entries = 1 + len(subgoal_rows) + len(action_rows)

        return GoalChartResponse(
            **chart_row,
            progress_pct=progress_pct,
            unique_entries_count=unique_entries,
            subgoals=subgoals,
        )

    async def _recalculate_rollups(self, chart_id: str, user_id: str, subgoal_id: Optional[str] = None) -> None:
        if subgoal_id:
            subgoal = await self._chart_repo.get_subgoal_by_id(subgoal_id, user_id)
            if subgoal:
                actions = await self._chart_repo.list_actions_for_subgoal(subgoal_id, user_id)
                new_sub_progress = compute_subgoal_progress(actions, subgoal.get("status", "active"))
                await self._chart_repo.update_subgoal(
                    subgoal_id,
                    user_id,
                    {"progress_pct": new_sub_progress},
                )

        chart = await self._chart_repo.get_chart_by_id(chart_id, user_id)
        if not chart:
            return
        if chart.get("chart_type") == "individual" and chart.get("goal_id"):
            subgoals = await self._chart_repo.list_subgoals(chart_id, user_id)
            new_goal_progress = compute_chart_progress(subgoals)
            await self._goal_repo.update(
                str(chart["goal_id"]),
                user_id,
                {"progress_pct": new_goal_progress},
            )

    async def get_or_create_master_chart(self, user_id: str) -> GoalChartResponse:
        try:
            chart = await self._chart_repo.get_master_chart(user_id)
            if not chart:
                chart = await self._chart_repo.create_chart(
                    {
                        "user_id": user_id,
                        "goal_id": None,
                        "chart_type": "master",
                        "title": "Master Life Chart",
                        "center_label": "My Life Vision",
                        "description": "Your 8 core life pillars and 64 actionable steps.",
                    }
                )
            return await self._hydrate_chart(chart, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to load Master Life Chart: {exc.message}",
            ) from exc

    async def get_or_create_goal_chart(self, user_id: str, goal_id: str) -> GoalChartResponse:
        try:
            goal = await self._goal_repo.get_by_id(goal_id, user_id)
            if not goal:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found.")
            chart = await self._chart_repo.get_individual_chart_by_goal(goal_id, user_id)
            if not chart:
                chart = await self._chart_repo.create_chart(
                    {
                        "user_id": user_id,
                        "goal_id": goal_id,
                        "chart_type": "individual",
                        "title": goal["title"],
                        "center_label": goal["title"],
                        "description": goal.get("description") or "",
                    }
                )
            return await self._hydrate_chart(chart, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to load goal chart: {exc.message}",
            ) from exc

    async def update_chart_center(
        self,
        user_id: str,
        chart_id: str,
        payload: ChartCenterUpdateRequest,
    ) -> GoalChartResponse:
        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide at least one chart center field to update.",
            )
        try:
            existing = await self._chart_repo.get_chart_by_id(chart_id, user_id)
            if not existing:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chart not found.")
            updated = await self._chart_repo.update_chart(chart_id, user_id, updates)
            if updated and updated.get("chart_type") == "individual" and updated.get("goal_id"):
                goal_updates: Dict = {}
                if "center_label" in updates and updates["center_label"]:
                    goal_updates["title"] = updates["center_label"].strip()
                elif "title" in updates:
                    goal_updates["title"] = updates["title"].strip()
                if goal_updates:
                    await self._goal_repo.update(str(updated["goal_id"]), user_id, goal_updates)
            return await self._hydrate_chart(updated or existing, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to update chart center: {exc.message}",
            ) from exc

    async def upsert_subgoal(
        self,
        user_id: str,
        chart_id: str,
        position: int,
        payload: SubgoalUpsertRequest,
    ) -> GoalChartResponse:
        if not (1 <= position <= 8):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Supporting goal position must be between 1 and 8.",
            )
        cat_id = str(payload.category_id) if payload.category_id else None
        try:
            chart = await self._chart_repo.get_chart_by_id(chart_id, user_id)
            if not chart:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chart not found.")
            await self._validate_category_access(user_id, cat_id)

            existing = await self._chart_repo.get_subgoal_by_position(chart_id, position, user_id)
            if existing:
                subgoal = await self._chart_repo.update_subgoal(
                    str(existing["id"]),
                    user_id,
                    {
                        "title": payload.title,
                        "description": payload.description,
                        "category_id": cat_id,
                        "status": payload.status,
                    },
                )
            else:
                subgoal = await self._chart_repo.create_subgoal(
                    {
                        "user_id": user_id,
                        "chart_id": chart_id,
                        "position": position,
                        "title": payload.title,
                        "description": payload.description,
                        "category_id": cat_id,
                        "status": payload.status,
                        "progress_pct": 100.0 if payload.status == "completed" else 0.0,
                    }
                )

            await self._recalculate_rollups(chart_id, user_id, str(subgoal["id"]))
            refreshed_chart = await self._chart_repo.get_chart_by_id(chart_id, user_id)
            return await self._hydrate_chart(refreshed_chart, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to save supporting goal: {exc.message}",
            ) from exc

    async def delete_subgoal(self, user_id: str, subgoal_id: str) -> GoalChartResponse:
        try:
            subgoal = await self._chart_repo.get_subgoal_by_id(subgoal_id, user_id)
            if not subgoal:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supporting goal not found.")
            chart_id = str(subgoal["chart_id"])
            await self._chart_repo.delete_subgoal(subgoal_id, user_id)
            await self._recalculate_rollups(chart_id, user_id)
            refreshed_chart = await self._chart_repo.get_chart_by_id(chart_id, user_id)
            return await self._hydrate_chart(refreshed_chart, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to delete supporting goal: {exc.message}",
            ) from exc

    async def upsert_action(
        self,
        user_id: str,
        subgoal_id: str,
        position: int,
        payload: ActionUpsertRequest,
    ) -> GoalChartResponse:
        if not (1 <= position <= 8):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Action position must be between 1 and 8.",
            )
        try:
            subgoal = await self._chart_repo.get_subgoal_by_id(subgoal_id, user_id)
            if not subgoal:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Supporting goal not found.")

            chart_id = str(subgoal["chart_id"])
            completed_at = datetime.now(timezone.utc).isoformat() if payload.is_completed else None
            progress_pct = 100.0 if payload.is_completed else 0.0

            existing = await self._chart_repo.get_action_by_position(subgoal_id, position, user_id)
            if existing:
                await self._chart_repo.update_action(
                    str(existing["id"]),
                    user_id,
                    {
                        "title": payload.title,
                        "description": payload.description,
                        "action_type": payload.action_type,
                        "is_completed": payload.is_completed,
                        "completed_at": completed_at,
                        "progress_pct": progress_pct,
                    },
                )
            else:
                await self._chart_repo.create_action(
                    {
                        "user_id": user_id,
                        "subgoal_id": subgoal_id,
                        "position": position,
                        "title": payload.title,
                        "description": payload.description,
                        "action_type": payload.action_type,
                        "is_completed": payload.is_completed,
                        "completed_at": completed_at,
                        "progress_pct": progress_pct,
                    }
                )

            await self._recalculate_rollups(chart_id, user_id, subgoal_id)
            refreshed_chart = await self._chart_repo.get_chart_by_id(chart_id, user_id)
            return await self._hydrate_chart(refreshed_chart, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to save action: {exc.message}",
            ) from exc

    async def delete_action(self, user_id: str, action_id: str) -> GoalChartResponse:
        try:
            action = await self._chart_repo.get_action_by_id(action_id, user_id)
            if not action:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action not found.")
            subgoal_id = str(action["subgoal_id"])
            subgoal = await self._chart_repo.get_subgoal_by_id(subgoal_id, user_id)
            chart_id = str(subgoal["chart_id"]) if subgoal else ""
            await self._chart_repo.delete_action(action_id, user_id)
            if chart_id:
                await self._recalculate_rollups(chart_id, user_id, subgoal_id)
                refreshed_chart = await self._chart_repo.get_chart_by_id(chart_id, user_id)
                return await self._hydrate_chart(refreshed_chart, user_id)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent chart not found.")
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to delete action: {exc.message}",
            ) from exc

    async def create_task_from_action(
        self,
        user_id: str,
        action_id: str,
        payload: CreateTaskFromActionRequest,
    ) -> TaskResponse:
        try:
            action = await self._chart_repo.get_action_by_id(action_id, user_id)
            if not action:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Action not found.")
            subgoal = await self._chart_repo.get_subgoal_by_id(str(action["subgoal_id"]), user_id)
            chart = await self._chart_repo.get_chart_by_id(str(subgoal["chart_id"]), user_id) if subgoal else None

            due_iso = None
            if payload.due_at:
                due_iso = (
                    payload.due_at.replace(tzinfo=timezone.utc).isoformat()
                    if payload.due_at.tzinfo is None
                    else payload.due_at.astimezone(timezone.utc).isoformat()
                )

            task_row = await self._task_repo.create(
                {
                    "user_id": user_id,
                    "title": payload.title or action["title"],
                    "description": action.get("description") or "",
                    "category_id": subgoal.get("category_id") if subgoal else None,
                    "goal_id": chart.get("goal_id") if chart else None,
                    "goal_action_id": action_id,
                    "priority": payload.priority,
                    "status": "pending",
                    "due_at": due_iso,
                    "estimated_minutes": payload.estimated_minutes,
                    "is_recurring": action.get("action_type") == "recurring",
                    "source": "goal_action",
                }
            )
            return TaskResponse(**task_row)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to create task from action: {exc.message}",
            ) from exc

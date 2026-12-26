"""Business logic service for Goal Management (Phase 3)."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status

from app.core.database import SupabaseRequestError
from app.repositories.category_repository import CategoryRepository
from app.repositories.chart_repository import ChartRepository
from app.repositories.goal_repository import GoalRepository
from app.schemas.goal import (
    GoalCreateRequest,
    GoalListResponse,
    GoalResponse,
    GoalUpdateRequest,
)


class GoalService:
    def __init__(
        self,
        repo: GoalRepository,
        category_repo: CategoryRepository,
        chart_repo: ChartRepository,
    ):
        self._repo = repo
        self._category_repo = category_repo
        self._chart_repo = chart_repo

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

    async def list_goals(
        self,
        user_id: str,
        status_filter: Optional[str] = None,
        category_id: Optional[str] = None,
    ) -> GoalListResponse:
        try:
            rows = await self._repo.list_for_user(user_id)
            charts = await self._chart_repo.list_charts_for_user(user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to load goals: {exc.message}",
            ) from exc

        chart_by_goal: Dict[str, str] = {}
        for ch in charts:
            if ch.get("chart_type") == "individual" and ch.get("goal_id"):
                chart_by_goal[str(ch["goal_id"])] = str(ch["id"])

        active_count = sum(1 for r in rows if r.get("status") == "active")
        completed_count = sum(1 for r in rows if r.get("status") == "completed")
        paused_count = sum(1 for r in rows if r.get("status") == "paused")

        non_archived = [r for r in rows if r.get("status") != "archived"]
        overall_progress = (
            round(sum(float(r.get("progress_pct") or 0.0) for r in non_archived) / len(non_archived), 2)
            if non_archived
            else 0.0
        )

        filtered: List[GoalResponse] = []
        for row in rows:
            if status_filter and row.get("status") != status_filter:
                continue
            if category_id and str(row.get("category_id") or "") != category_id:
                continue
            filtered.append(
                GoalResponse(
                    **row,
                    chart_id=chart_by_goal.get(str(row["id"])),
                )
            )

        return GoalListResponse(
            goals=filtered,
            overall_progress_pct=overall_progress,
            active_count=active_count,
            completed_count=completed_count,
            paused_count=paused_count,
        )

    async def get_goal(self, user_id: str, goal_id: str) -> GoalResponse:
        try:
            row = await self._repo.get_by_id(goal_id, user_id)
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found.")
            chart = await self._chart_repo.get_individual_chart_by_goal(goal_id, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to load goal: {exc.message}",
            ) from exc

        return GoalResponse(**row, chart_id=chart["id"] if chart else None)

    async def create_goal(self, user_id: str, payload: GoalCreateRequest) -> GoalResponse:
        cat_id = str(payload.category_id) if payload.category_id else None
        try:
            await self._validate_category_access(user_id, cat_id)
            completed_at = (
                datetime.now(timezone.utc).isoformat()
                if payload.status == "completed"
                else None
            )
            progress = 100.0 if payload.status == "completed" else 0.0
            row = await self._repo.create(
                {
                    "user_id": user_id,
                    "title": payload.title,
                    "description": payload.description,
                    "category_id": cat_id,
                    "priority": payload.priority,
                    "status": payload.status,
                    "start_date": payload.start_date.isoformat() if payload.start_date else None,
                    "target_date": payload.target_date.isoformat() if payload.target_date else None,
                    "progress_pct": progress,
                    "notes": payload.notes,
                    "completed_at": completed_at,
                }
            )
            # Automatically initialize this goal's individual 9×9 Mandala chart
            chart = await self._chart_repo.create_chart(
                {
                    "user_id": user_id,
                    "goal_id": row["id"],
                    "chart_type": "individual",
                    "title": payload.title,
                    "center_label": payload.title,
                    "description": payload.description,
                }
            )
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to create goal: {exc.message}",
            ) from exc

        return GoalResponse(**row, chart_id=chart["id"] if chart else None)

    async def update_goal(
        self,
        user_id: str,
        goal_id: str,
        payload: GoalUpdateRequest,
    ) -> GoalResponse:
        updates: Dict[str, Any] = payload.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide at least one goal field to update.",
            )

        try:
            existing = await self._repo.get_by_id(goal_id, user_id)
            if not existing:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found.")

            # Validate merged start_date <= target_date
            start_val = updates["start_date"].isoformat() if updates.get("start_date") else (
                None if "start_date" in updates else existing.get("start_date")
            )
            target_val = updates["target_date"].isoformat() if updates.get("target_date") else (
                None if "target_date" in updates else existing.get("target_date")
            )
            if start_val and target_val and target_val < start_val:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Target date must be on or after the start date.",
                )

            if "category_id" in updates:
                cat_id = str(updates["category_id"]) if updates["category_id"] else None
                await self._validate_category_access(user_id, cat_id)
                updates["category_id"] = cat_id

            if "start_date" in updates:
                updates["start_date"] = start_val
            if "target_date" in updates:
                updates["target_date"] = target_val

            if "status" in updates:
                new_status = updates["status"]
                if new_status == "completed" and existing.get("status") != "completed":
                    updates["completed_at"] = datetime.now(timezone.utc).isoformat()
                elif new_status != "completed":
                    updates["completed_at"] = None

            updated = await self._repo.update(goal_id, user_id, updates)

            chart = await self._chart_repo.get_individual_chart_by_goal(goal_id, user_id)
            if chart and "title" in updates:
                await self._chart_repo.update_chart(
                    str(chart["id"]),
                    user_id,
                    {"title": updates["title"], "center_label": updates["title"]},
                )
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to update goal: {exc.message}",
            ) from exc

        if not updated:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found.")
        return GoalResponse(**updated, chart_id=chart["id"] if chart else None)

    async def delete_goal(self, user_id: str, goal_id: str) -> None:
        try:
            deleted = await self._repo.delete(goal_id, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to delete goal: {exc.message}",
            ) from exc
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found.")

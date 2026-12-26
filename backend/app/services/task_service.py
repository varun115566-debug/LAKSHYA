"""Business logic service for Phase 2 task management and timezone-aware views."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException, status

from app.core.database import SupabaseRequestError
from app.repositories.category_repository import CategoryRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.schemas.task import (
    TaskCountsResponse,
    TaskCreateRequest,
    TaskListResponse,
    TaskResponse,
    TaskUpdateRequest,
    TaskView,
)

PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}
CLOSED_STATUSES = {"completed", "cancelled"}


def _safe_zoneinfo(tz_name: Optional[str]) -> ZoneInfo:
    if not tz_name:
        return ZoneInfo("UTC")
    try:
        return ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def _parse_iso_dt(value: Any) -> Optional[datetime]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def classify_task(
    task_row: Dict[str, Any],
    user_tz: ZoneInfo,
    now_utc: datetime,
) -> Dict[str, bool]:
    """Classify a task into Today / Upcoming / Overdue / Completed in the user's timezone."""
    task_status = task_row.get("status", "pending")
    is_completed = task_status == "completed"
    is_cancelled = task_status == "cancelled"
    due_dt = _parse_iso_dt(task_row.get("due_at"))

    if is_completed:
        return {"today": False, "upcoming": False, "overdue": False, "completed": True}
    if is_cancelled or due_dt is None:
        return {"today": False, "upcoming": False, "overdue": False, "completed": False}

    local_now_date = now_utc.astimezone(user_tz).date()
    local_due_date = due_dt.astimezone(user_tz).date()

    is_overdue = local_due_date < local_now_date
    is_today = local_due_date == local_now_date
    is_upcoming = local_due_date > local_now_date

    return {
        "today": is_today,
        "upcoming": is_upcoming,
        "overdue": is_overdue,
        "completed": False,
    }


def compute_task_counts(
    rows: List[Dict[str, Any]],
    user_tz: ZoneInfo,
    now_utc: datetime,
) -> TaskCountsResponse:
    today_count = 0
    upcoming_count = 0
    overdue_count = 0
    completed_count = 0
    pending_count = 0
    in_progress_count = 0
    daily_total_due = 0
    daily_completed_due = 0

    local_today = now_utc.astimezone(user_tz).date()

    for row in rows:
        flags = classify_task(row, user_tz, now_utc)
        st = row.get("status", "pending")
        if flags["today"]:
            today_count += 1
        if flags["upcoming"]:
            upcoming_count += 1
        if flags["overdue"]:
            overdue_count += 1
        if flags["completed"]:
            completed_count += 1
        if st == "pending":
            pending_count += 1
        elif st == "in_progress":
            in_progress_count += 1

        # Daily completion percentage based on tasks due today (excluding cancelled)
        due_dt = _parse_iso_dt(row.get("due_at"))
        if st != "cancelled" and due_dt is not None and due_dt.astimezone(user_tz).date() == local_today:
            daily_total_due += 1
            if st == "completed":
                daily_completed_due += 1

    completion_pct = (
        round((daily_completed_due / daily_total_due) * 100, 1)
        if daily_total_due > 0
        else 0.0
    )

    return TaskCountsResponse(
        today=today_count,
        upcoming=upcoming_count,
        overdue=overdue_count,
        completed=completed_count,
        all=len(rows),
        pending=pending_count,
        in_progress=in_progress_count,
        completion_pct=completion_pct,
    )


class TaskService:
    def __init__(
        self,
        repo: TaskRepository,
        user_repo: UserRepository,
        category_repo: CategoryRepository,
    ):
        self._repo = repo
        self._user_repo = user_repo
        self._category_repo = category_repo

    async def _get_user_timezone(self, user_id: str) -> str:
        profile = await self._user_repo.get_profile(user_id)
        return str((profile or {}).get("timezone") or "UTC")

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

    async def list_tasks(
        self,
        user_id: str,
        view: TaskView = "all",
        category_id: Optional[str] = None,
        priority: Optional[str] = None,
        search: Optional[str] = None,
        now_utc: Optional[datetime] = None,
    ) -> TaskListResponse:
        now = now_utc or datetime.now(timezone.utc)
        try:
            tz_name = await self._get_user_timezone(user_id)
            rows = await self._repo.list_all_for_user(user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to load tasks: {exc.message}",
            ) from exc

        user_tz = _safe_zoneinfo(tz_name)
        counts = compute_task_counts(rows, user_tz, now)
        query = (search or "").strip().lower()

        filtered: List[Dict[str, Any]] = []
        for row in rows:
            if view != "all":
                flags = classify_task(row, user_tz, now)
                if not flags.get(view, False):
                    continue
            if category_id and str(row.get("category_id") or "") != category_id:
                continue
            if priority and row.get("priority") != priority:
                continue
            if query:
                haystack = f"{row.get('title', '')} {row.get('description', '')}".lower()
                if query not in haystack:
                    continue
            filtered.append(row)

        filtered.sort(
            key=lambda r: (
                1 if r.get("status") in CLOSED_STATUSES else 0,
                PRIORITY_RANK.get(r.get("priority", "medium"), 1),
                _parse_iso_dt(r.get("due_at")) or datetime.max.replace(tzinfo=timezone.utc),
            )
        )

        return TaskListResponse(
            tasks=[TaskResponse(**row) for row in filtered],
            counts=counts,
            timezone=tz_name,
        )

    async def get_task(self, user_id: str, task_id: str) -> TaskResponse:
        try:
            row = await self._repo.get_by_id(task_id, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to load task: {exc.message}",
            ) from exc
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")
        return TaskResponse(**row)

    async def create_task(self, user_id: str, payload: TaskCreateRequest) -> TaskResponse:
        cat_id = str(payload.category_id) if payload.category_id else None
        try:
            await self._validate_category_access(user_id, cat_id)
            due_iso = (
                payload.due_at.astimezone(timezone.utc).isoformat()
                if payload.due_at
                else None
            )
            if payload.due_at and payload.due_at.tzinfo is None:
                due_iso = payload.due_at.replace(tzinfo=timezone.utc).isoformat()

            completed_at = (
                datetime.now(timezone.utc).isoformat()
                if payload.status == "completed"
                else None
            )

            row = await self._repo.create(
                {
                    "user_id": user_id,
                    "title": payload.title,
                    "description": payload.description,
                    "category_id": cat_id,
                    "priority": payload.priority,
                    "status": payload.status,
                    "due_at": due_iso,
                    "estimated_minutes": payload.estimated_minutes,
                    "is_recurring": False,
                    "completed_at": completed_at,
                    "source": "manual",
                }
            )
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to create task: {exc.message}",
            ) from exc

        return TaskResponse(**row)

    async def update_task(
        self,
        user_id: str,
        task_id: str,
        payload: TaskUpdateRequest,
    ) -> TaskResponse:
        updates: Dict[str, Any] = payload.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide at least one task field to update.",
            )

        try:
            existing = await self._repo.get_by_id(task_id, user_id)
            if not existing:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")

            if "category_id" in updates:
                cat_id = str(updates["category_id"]) if updates["category_id"] else None
                await self._validate_category_access(user_id, cat_id)
                updates["category_id"] = cat_id

            if "due_at" in updates:
                dt = updates["due_at"]
                if dt is None:
                    updates["due_at"] = None
                elif dt.tzinfo is None:
                    updates["due_at"] = dt.replace(tzinfo=timezone.utc).isoformat()
                else:
                    updates["due_at"] = dt.astimezone(timezone.utc).isoformat()

            if "status" in updates:
                new_status = updates["status"]
                if new_status == "completed" and existing.get("status") != "completed":
                    updates["completed_at"] = datetime.now(timezone.utc).isoformat()
                elif new_status != "completed":
                    updates["completed_at"] = None

            updated = await self._repo.update(task_id, user_id, updates)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to update task: {exc.message}",
            ) from exc

        if not updated:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")
        return TaskResponse(**updated)

    async def delete_task(self, user_id: str, task_id: str) -> None:
        try:
            deleted = await self._repo.delete(task_id, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to delete task: {exc.message}",
            ) from exc
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")

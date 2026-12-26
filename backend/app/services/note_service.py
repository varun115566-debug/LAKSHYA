"""Service layer for Notes & Ideas, including note->task and idea->goal conversion."""

from typing import Optional

from fastapi import HTTPException, status

from app.core.database import SupabaseRequestError
from app.repositories.category_repository import CategoryRepository
from app.repositories.chart_repository import ChartRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.note_repository import NoteRepository
from app.repositories.task_repository import TaskRepository
from app.schemas.goal import GoalResponse
from app.schemas.note import NoteCreateRequest, NoteListResponse, NoteResponse, NoteUpdateRequest
from app.schemas.task import TaskResponse


class NoteService:
    def __init__(
        self,
        repo: NoteRepository,
        category_repo: CategoryRepository,
        task_repo: TaskRepository,
        goal_repo: GoalRepository,
        chart_repo: ChartRepository,
    ):
        self._repo = repo
        self._category_repo = category_repo
        self._task_repo = task_repo
        self._goal_repo = goal_repo
        self._chart_repo = chart_repo

    async def _validate_refs(
        self,
        user_id: str,
        category_id: Optional[str],
        goal_id: Optional[str],
    ) -> None:
        if category_id:
            cat = await self._category_repo.get_by_id(category_id)
            if not cat:
                raise HTTPException(status_code=404, detail="Selected category not found.")
            if not cat.get("is_default") and str(cat.get("user_id")) != user_id:
                raise HTTPException(status_code=403, detail="Cannot use another user's category.")
        if goal_id:
            goal = await self._goal_repo.get_by_id(goal_id, user_id)
            if not goal:
                raise HTTPException(status_code=404, detail="Selected goal not found.")

    async def list_notes(
        self,
        user_id: str,
        note_type: Optional[str] = None,
        category_id: Optional[str] = None,
    ) -> NoteListResponse:
        try:
            rows = await self._repo.list_for_user(user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to load notes: {exc.message}") from exc

        notes_count = sum(1 for r in rows if r.get("note_type") == "note" and not r.get("is_archived"))
        ideas_count = sum(1 for r in rows if r.get("note_type") == "idea" and not r.get("is_archived"))

        filtered = []
        for r in rows:
            if note_type and r.get("note_type") != note_type:
                continue
            if category_id and str(r.get("category_id") or "") != category_id:
                continue
            filtered.append(NoteResponse(**r))

        return NoteListResponse(notes=filtered, notes_count=notes_count, ideas_count=ideas_count)

    async def create_note(self, user_id: str, payload: NoteCreateRequest) -> NoteResponse:
        cat_id = str(payload.category_id) if payload.category_id else None
        goal_id = str(payload.goal_id) if payload.goal_id else None
        try:
            await self._validate_refs(user_id, cat_id, goal_id)
            row = await self._repo.create(
                {
                    "user_id": user_id,
                    "note_type": payload.note_type,
                    "title": payload.title,
                    "content": payload.content,
                    "category_id": cat_id,
                    "goal_id": goal_id,
                }
            )
            return NoteResponse(**row)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to save note: {exc.message}") from exc

    async def update_note(
        self,
        user_id: str,
        note_id: str,
        payload: NoteUpdateRequest,
    ) -> NoteResponse:
        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException(status_code=400, detail="Provide at least one field to update.")
        try:
            existing = await self._repo.get_by_id(note_id, user_id)
            if not existing:
                raise HTTPException(status_code=404, detail="Note not found.")

            cat_id = str(updates["category_id"]) if updates.get("category_id") else None
            goal_id = str(updates["goal_id"]) if updates.get("goal_id") else None
            await self._validate_refs(
                user_id,
                cat_id if "category_id" in updates else None,
                goal_id if "goal_id" in updates else None,
            )
            if "category_id" in updates:
                updates["category_id"] = cat_id
            if "goal_id" in updates:
                updates["goal_id"] = goal_id

            updated = await self._repo.update(note_id, user_id, updates)
            return NoteResponse(**updated)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to update note: {exc.message}") from exc

    async def delete_note(self, user_id: str, note_id: str) -> None:
        try:
            deleted = await self._repo.delete(note_id, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to delete note: {exc.message}") from exc
        if not deleted:
            raise HTTPException(status_code=404, detail="Note not found.")

    async def convert_to_task(self, user_id: str, note_id: str) -> TaskResponse:
        try:
            note = await self._repo.get_by_id(note_id, user_id)
            if not note:
                raise HTTPException(status_code=404, detail="Note not found.")
            task = await self._task_repo.create(
                {
                    "user_id": user_id,
                    "title": note["title"],
                    "description": note.get("content") or "",
                    "category_id": note.get("category_id"),
                    "goal_id": note.get("goal_id"),
                    "priority": "medium",
                    "status": "pending",
                    "source": "note",
                }
            )
            await self._repo.update(note_id, user_id, {"converted_task_id": task["id"]})
            return TaskResponse(**task)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to convert note to task: {exc.message}",
            ) from exc

    async def convert_to_goal(self, user_id: str, note_id: str) -> GoalResponse:
        try:
            note = await self._repo.get_by_id(note_id, user_id)
            if not note:
                raise HTTPException(status_code=404, detail="Note not found.")
            goal = await self._goal_repo.create(
                {
                    "user_id": user_id,
                    "title": note["title"][:160],
                    "description": (note.get("content") or "")[:2000],
                    "category_id": note.get("category_id"),
                    "priority": "medium",
                    "status": "active",
                    "progress_pct": 0.0,
                    "notes": note.get("content") or "",
                }
            )
            chart = await self._chart_repo.create_chart(
                {
                    "user_id": user_id,
                    "goal_id": goal["id"],
                    "chart_type": "individual",
                    "title": goal["title"],
                    "center_label": goal["title"],
                    "description": goal.get("description") or "",
                }
            )
            await self._repo.update(note_id, user_id, {"converted_goal_id": goal["id"]})
            return GoalResponse(**goal, chart_id=chart["id"] if chart else None)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to convert idea to goal: {exc.message}",
            ) from exc

"""Repository for user tasks backed by Supabase PostgREST under caller RLS."""

from typing import Any, Dict, List, Optional

from app.core.database import SupabaseRestClient


class TaskRepository:
    def __init__(self, db: SupabaseRestClient):
        self._db = db

    async def list_all_for_user(self, user_id: str) -> List[Dict[str, Any]]:
        return await self._db.select(
            "tasks",
            params={
                "user_id": f"eq.{user_id}",
                "select": "*",
                "order": "due_at.asc.nullslast,created_at.desc",
            },
        )

    async def get_by_id(self, task_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "tasks",
            params={
                "id": f"eq.{task_id}",
                "user_id": f"eq.{user_id}",
                "select": "*",
            },
        )

    async def create(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("tasks", payload)

    async def update(
        self,
        task_id: str,
        user_id: str,
        payload: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "tasks",
            params={"id": f"eq.{task_id}", "user_id": f"eq.{user_id}"},
            payload=payload,
        )

    async def delete(self, task_id: str, user_id: str) -> bool:
        return await self._db.delete(
            "tasks",
            params={"id": f"eq.{task_id}", "user_id": f"eq.{user_id}"},
        )

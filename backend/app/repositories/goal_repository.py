"""Repository for goals backed by Supabase PostgREST under caller RLS."""

from typing import Any, Dict, List, Optional

from app.core.database import SupabaseRestClient


class GoalRepository:
    def __init__(self, db: SupabaseRestClient):
        self._db = db

    async def list_for_user(self, user_id: str) -> List[Dict[str, Any]]:
        return await self._db.select(
            "goals",
            params={
                "user_id": f"eq.{user_id}",
                "select": "*",
                "order": "created_at.desc",
            },
        )

    async def get_by_id(self, goal_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "goals",
            params={
                "id": f"eq.{goal_id}",
                "user_id": f"eq.{user_id}",
                "select": "*",
            },
        )

    async def create(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("goals", payload)

    async def update(
        self,
        goal_id: str,
        user_id: str,
        payload: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "goals",
            params={"id": f"eq.{goal_id}", "user_id": f"eq.{user_id}"},
            payload=payload,
        )

    async def delete(self, goal_id: str, user_id: str) -> bool:
        return await self._db.delete(
            "goals",
            params={"id": f"eq.{goal_id}", "user_id": f"eq.{user_id}"},
        )

"""Repository for Notes and Ideas (Phase 4)."""

from typing import Any, Dict, List, Optional

from app.core.database import SupabaseRestClient


class NoteRepository:
    def __init__(self, db: SupabaseRestClient):
        self._db = db

    async def list_for_user(self, user_id: str) -> List[Dict[str, Any]]:
        return await self._db.select(
            "notes",
            params={
                "user_id": f"eq.{user_id}",
                "select": "*",
                "order": "updated_at.desc",
            },
        )

    async def get_by_id(self, note_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "notes",
            params={"id": f"eq.{note_id}", "user_id": f"eq.{user_id}", "select": "*"},
        )

    async def create(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("notes", payload)

    async def update(
        self,
        note_id: str,
        user_id: str,
        payload: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "notes",
            params={"id": f"eq.{note_id}", "user_id": f"eq.{user_id}"},
            payload=payload,
        )

    async def delete(self, note_id: str, user_id: str) -> bool:
        return await self._db.delete(
            "notes",
            params={"id": f"eq.{note_id}", "user_id": f"eq.{user_id}"},
        )

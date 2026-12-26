"""Repository for user profile, preferences, and Phase 1 workspace counts."""

from typing import Any, Dict, Optional

from app.core.database import SupabaseRestClient


class UserRepository:
    def __init__(self, db: SupabaseRestClient):
        self._db = db

    async def get_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "profiles",
            params={"id": f"eq.{user_id}", "select": "*"},
        )

    async def ensure_profile(self, user_id: str, email: Optional[str]) -> Dict[str, Any]:
        existing = await self.get_profile(user_id)
        if existing:
            return existing
        return await self._db.insert(
            "profiles",
            {"id": user_id, "email": email, "full_name": "", "timezone": "UTC"},
        )

    async def update_profile(self, user_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "profiles",
            params={"id": f"eq.{user_id}"},
            payload=updates,
        )

    async def get_preferences(self, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "user_preferences",
            params={"user_id": f"eq.{user_id}", "select": "*"},
        )

    async def ensure_preferences(self, user_id: str) -> Dict[str, Any]:
        existing = await self.get_preferences(user_id)
        if existing:
            return existing
        return await self._db.insert("user_preferences", {"user_id": user_id})

    async def update_preferences(
        self,
        user_id: str,
        updates: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "user_preferences",
            params={"user_id": f"eq.{user_id}"},
            payload=updates,
        )

    async def get_workspace_counts(self, user_id: str) -> Dict[str, int]:
        categories_count = await self._db.count("categories")
        goals_count = await self._db.count("goals", params={"user_id": f"eq.{user_id}"})
        tasks_count = await self._db.count("tasks", params={"user_id": f"eq.{user_id}"})
        return {
            "categories": categories_count,
            "goals": goals_count,
            "tasks": tasks_count,
        }

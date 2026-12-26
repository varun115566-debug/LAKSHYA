"""Repository for default and user-defined categories."""

from typing import Any, Dict, List, Optional

from app.core.database import SupabaseRestClient


class CategoryRepository:
    def __init__(self, db: SupabaseRestClient):
        self._db = db

    async def list_visible(self) -> List[Dict[str, Any]]:
        return await self._db.select(
            "categories",
            params={
                "select": "*",
                "order": "is_default.desc,sort_order.asc,name.asc",
            },
        )

    async def get_by_id(self, category_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "categories",
            params={"id": f"eq.{category_id}", "select": "*"},
        )

    async def create(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("categories", payload)

    async def delete_own(self, category_id: str, user_id: str) -> bool:
        return await self._db.delete(
            "categories",
            params={
                "id": f"eq.{category_id}",
                "user_id": f"eq.{user_id}",
                "is_default": "eq.false",
            },
        )

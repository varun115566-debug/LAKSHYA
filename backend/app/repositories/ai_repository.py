"""Repository for AI interactions, daily plans, accountability logs, and recovery plans."""

from typing import Any, Dict, List, Optional

from app.core.database import SupabaseRestClient


class AIRepository:
    def __init__(self, db: SupabaseRestClient):
        self._db = db

    # AI Interactions audit log
    async def create_interaction(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("ai_interactions", payload)

    async def update_interaction(
        self,
        interaction_id: str,
        user_id: str,
        payload: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "ai_interactions",
            params={"id": f"eq.{interaction_id}", "user_id": f"eq.{user_id}"},
            payload=payload,
        )

    # Daily Plans
    async def get_daily_plan_by_date(self, user_id: str, plan_date_iso: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "daily_plans",
            params={
                "user_id": f"eq.{user_id}",
                "plan_date": f"eq.{plan_date_iso}",
                "select": "*",
            },
        )

    async def get_daily_plan_by_id(self, plan_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "daily_plans",
            params={"id": f"eq.{plan_id}", "user_id": f"eq.{user_id}", "select": "*"},
        )

    async def create_daily_plan(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("daily_plans", payload)

    async def update_daily_plan(
        self,
        plan_id: str,
        user_id: str,
        payload: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "daily_plans",
            params={"id": f"eq.{plan_id}", "user_id": f"eq.{user_id}"},
            payload=payload,
        )

    async def list_plan_items(self, plan_id: str, user_id: str) -> List[Dict[str, Any]]:
        return await self._db.select(
            "daily_plan_items",
            params={
                "daily_plan_id": f"eq.{plan_id}",
                "user_id": f"eq.{user_id}",
                "select": "*",
                "order": "sort_order.asc",
            },
        )

    async def replace_plan_items(
        self,
        plan_id: str,
        user_id: str,
        items: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        await self._db.delete(
            "daily_plan_items",
            params={"daily_plan_id": f"eq.{plan_id}", "user_id": f"eq.{user_id}"},
        )
        created: List[Dict[str, Any]] = []
        for idx, item in enumerate(items):
            row = await self._db.insert(
                "daily_plan_items",
                {
                    "user_id": user_id,
                    "daily_plan_id": plan_id,
                    "sort_order": idx,
                    **item,
                },
            )
            created.append(row)
        return created

    # Accountability & Recovery
    async def list_accountability_logs(self, user_id: str) -> List[Dict[str, Any]]:
        return await self._db.select(
            "accountability_logs",
            params={"user_id": f"eq.{user_id}", "select": "*", "order": "logged_at.desc"},
        )

    async def create_accountability_log(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("accountability_logs", payload)

    async def list_recovery_plans(self, user_id: str) -> List[Dict[str, Any]]:
        return await self._db.select(
            "recovery_plans",
            params={"user_id": f"eq.{user_id}", "select": "*", "order": "created_at.desc"},
        )

    async def get_recovery_plan(self, recovery_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "recovery_plans",
            params={"id": f"eq.{recovery_id}", "user_id": f"eq.{user_id}", "select": "*"},
        )

    async def create_recovery_plan(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("recovery_plans", payload)

    async def update_recovery_plan(
        self,
        recovery_id: str,
        user_id: str,
        payload: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "recovery_plans",
            params={"id": f"eq.{recovery_id}", "user_id": f"eq.{user_id}"},
            payload=payload,
        )

"""Repository for recurrence rules and task occurrences (Phase 4)."""

from typing import Any, Dict, List, Optional

from app.core.database import SupabaseRestClient


class RecurrenceRepository:
    def __init__(self, db: SupabaseRestClient):
        self._db = db

    async def list_rules(self, user_id: str) -> List[Dict[str, Any]]:
        return await self._db.select(
            "recurrence_rules",
            params={"user_id": f"eq.{user_id}", "select": "*", "order": "created_at.desc"},
        )

    async def get_rule(self, rule_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "recurrence_rules",
            params={"id": f"eq.{rule_id}", "user_id": f"eq.{user_id}", "select": "*"},
        )

    async def create_rule(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("recurrence_rules", payload)

    async def update_rule(
        self,
        rule_id: str,
        user_id: str,
        payload: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "recurrence_rules",
            params={"id": f"eq.{rule_id}", "user_id": f"eq.{user_id}"},
            payload=payload,
        )

    async def list_occurrences(
        self,
        user_id: str,
        task_id: Optional[str] = None,
        goal_action_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {
            "user_id": f"eq.{user_id}",
            "select": "*",
            "order": "scheduled_date.desc",
        }
        if task_id:
            params["task_id"] = f"eq.{task_id}"
        if goal_action_id:
            params["goal_action_id"] = f"eq.{goal_action_id}"
        return await self._db.select("task_occurrences", params=params)

    async def list_occurrences_for_actions(
        self,
        action_ids: List[str],
        user_id: str,
    ) -> List[Dict[str, Any]]:
        if not action_ids:
            return []
        joined = ",".join(action_ids)
        return await self._db.select(
            "task_occurrences",
            params={
                "goal_action_id": f"in.({joined})",
                "user_id": f"eq.{user_id}",
                "select": "*",
                "order": "scheduled_date.asc",
            },
        )

    async def get_occurrence(self, occurrence_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "task_occurrences",
            params={"id": f"eq.{occurrence_id}", "user_id": f"eq.{user_id}", "select": "*"},
        )

    async def create_occurrence(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("task_occurrences", payload)

    async def update_occurrence(
        self,
        occurrence_id: str,
        user_id: str,
        payload: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "task_occurrences",
            params={"id": f"eq.{occurrence_id}", "user_id": f"eq.{user_id}"},
            payload=payload,
        )

    async def list_progress_history(self, user_id: str) -> List[Dict[str, Any]]:
        return await self._db.select(
            "goal_progress_history",
            params={
                "user_id": f"eq.{user_id}",
                "select": "*",
                "order": "recorded_date.asc",
            },
        )

    async def record_progress_history(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("goal_progress_history", payload)

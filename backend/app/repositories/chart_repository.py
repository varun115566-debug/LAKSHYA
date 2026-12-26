"""Repository for 9×9 Mandala goal charts, supporting goals, and actions."""

from typing import Any, Dict, List, Optional

from app.core.database import SupabaseRestClient


class ChartRepository:
    def __init__(self, db: SupabaseRestClient):
        self._db = db

    async def get_master_chart(self, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "goal_charts",
            params={
                "user_id": f"eq.{user_id}",
                "chart_type": "eq.master",
                "select": "*",
            },
        )

    async def get_individual_chart_by_goal(
        self,
        goal_id: str,
        user_id: str,
    ) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "goal_charts",
            params={
                "user_id": f"eq.{user_id}",
                "goal_id": f"eq.{goal_id}",
                "chart_type": "eq.individual",
                "select": "*",
            },
        )

    async def get_chart_by_id(self, chart_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "goal_charts",
            params={
                "id": f"eq.{chart_id}",
                "user_id": f"eq.{user_id}",
                "select": "*",
            },
        )

    async def list_charts_for_user(self, user_id: str) -> List[Dict[str, Any]]:
        return await self._db.select(
            "goal_charts",
            params={"user_id": f"eq.{user_id}", "select": "*"},
        )

    async def create_chart(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("goal_charts", payload)

    async def update_chart(
        self,
        chart_id: str,
        user_id: str,
        payload: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "goal_charts",
            params={"id": f"eq.{chart_id}", "user_id": f"eq.{user_id}"},
            payload=payload,
        )

    # Subgoals (positions 1..8)
    async def list_subgoals(self, chart_id: str, user_id: str) -> List[Dict[str, Any]]:
        return await self._db.select(
            "goal_subgoals",
            params={
                "chart_id": f"eq.{chart_id}",
                "user_id": f"eq.{user_id}",
                "select": "*",
                "order": "position.asc",
            },
        )

    async def get_subgoal_by_position(
        self,
        chart_id: str,
        position: int,
        user_id: str,
    ) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "goal_subgoals",
            params={
                "chart_id": f"eq.{chart_id}",
                "position": f"eq.{position}",
                "user_id": f"eq.{user_id}",
                "select": "*",
            },
        )

    async def get_subgoal_by_id(self, subgoal_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "goal_subgoals",
            params={
                "id": f"eq.{subgoal_id}",
                "user_id": f"eq.{user_id}",
                "select": "*",
            },
        )

    async def create_subgoal(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("goal_subgoals", payload)

    async def update_subgoal(
        self,
        subgoal_id: str,
        user_id: str,
        payload: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "goal_subgoals",
            params={"id": f"eq.{subgoal_id}", "user_id": f"eq.{user_id}"},
            payload=payload,
        )

    async def delete_subgoal(self, subgoal_id: str, user_id: str) -> bool:
        return await self._db.delete(
            "goal_subgoals",
            params={"id": f"eq.{subgoal_id}", "user_id": f"eq.{user_id}"},
        )

    # Actions (positions 1..8 under each subgoal)
    async def list_actions_for_subgoals(
        self,
        subgoal_ids: List[str],
        user_id: str,
    ) -> List[Dict[str, Any]]:
        if not subgoal_ids:
            return []
        joined = ",".join(subgoal_ids)
        return await self._db.select(
            "goal_actions",
            params={
                "subgoal_id": f"in.({joined})",
                "user_id": f"eq.{user_id}",
                "select": "*",
                "order": "position.asc",
            },
        )

    async def list_actions_for_subgoal(self, subgoal_id: str, user_id: str) -> List[Dict[str, Any]]:
        return await self._db.select(
            "goal_actions",
            params={
                "subgoal_id": f"eq.{subgoal_id}",
                "user_id": f"eq.{user_id}",
                "select": "*",
                "order": "position.asc",
            },
        )

    async def get_action_by_position(
        self,
        subgoal_id: str,
        position: int,
        user_id: str,
    ) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "goal_actions",
            params={
                "subgoal_id": f"eq.{subgoal_id}",
                "position": f"eq.{position}",
                "user_id": f"eq.{user_id}",
                "select": "*",
            },
        )

    async def get_action_by_id(self, action_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "goal_actions",
            params={
                "id": f"eq.{action_id}",
                "user_id": f"eq.{user_id}",
                "select": "*",
            },
        )

    async def create_action(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("goal_actions", payload)

    async def update_action(
        self,
        action_id: str,
        user_id: str,
        payload: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "goal_actions",
            params={"id": f"eq.{action_id}", "user_id": f"eq.{user_id}"},
            payload=payload,
        )

    async def delete_action(self, action_id: str, user_id: str) -> bool:
        return await self._db.delete(
            "goal_actions",
            params={"id": f"eq.{action_id}", "user_id": f"eq.{user_id}"},
        )

    async def list_linked_tasks_for_actions(
        self,
        action_ids: List[str],
        user_id: str,
    ) -> List[Dict[str, Any]]:
        if not action_ids:
            return []
        joined = ",".join(action_ids)
        return await self._db.select(
            "tasks",
            params={
                "goal_action_id": f"in.({joined})",
                "user_id": f"eq.{user_id}",
                "select": "id,goal_action_id,status",
            },
        )

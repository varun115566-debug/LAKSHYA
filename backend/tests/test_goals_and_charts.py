"""Tests for Phase 3 Goal Management and 9×9 Mandala Life Chart system."""

from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.v1.charts import get_chart_service
from app.api.v1.goals import get_goal_service
from app.main import app
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.services.chart_service import ChartService
from app.services.goal_service import GoalService

USER_ID = str(uuid4())
DEFAULT_CAT_ID = str(uuid4())


class FakeCategoryRepo:
    async def get_by_id(self, category_id):
        if category_id == DEFAULT_CAT_ID:
            return {"id": DEFAULT_CAT_ID, "user_id": None, "name": "Career", "is_default": True}
        return None


class FakeTaskRepo:
    def __init__(self):
        self.rows = []

    async def create(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.rows.append(row)
        return row


class FakeGoalRepo:
    def __init__(self):
        self.rows = []

    async def list_for_user(self, user_id):
        return [r for r in self.rows if r["user_id"] == user_id]

    async def get_by_id(self, goal_id, user_id):
        return next((r for r in self.rows if r["id"] == goal_id and r["user_id"] == user_id), None)

    async def create(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.rows.append(row)
        return row

    async def update(self, goal_id, user_id, payload):
        row = await self.get_by_id(goal_id, user_id)
        if not row:
            return None
        row.update(payload)
        return row

    async def delete(self, goal_id, user_id):
        for i, r in enumerate(self.rows):
            if r["id"] == goal_id and r["user_id"] == user_id:
                del self.rows[i]
                return True
        return False


class FakeChartRepo:
    def __init__(self, task_repo: FakeTaskRepo):
        self.charts = []
        self.subgoals = []
        self.actions = []
        self._task_repo = task_repo

    async def get_master_chart(self, user_id):
        return next(
            (c for c in self.charts if c["user_id"] == user_id and c["chart_type"] == "master"),
            None,
        )

    async def get_individual_chart_by_goal(self, goal_id, user_id):
        return next(
            (
                c
                for c in self.charts
                if c["user_id"] == user_id and c["goal_id"] == goal_id and c["chart_type"] == "individual"
            ),
            None,
        )

    async def get_chart_by_id(self, chart_id, user_id):
        return next((c for c in self.charts if c["id"] == chart_id and c["user_id"] == user_id), None)

    async def list_charts_for_user(self, user_id):
        return [c for c in self.charts if c["user_id"] == user_id]

    async def create_chart(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.charts.append(row)
        return row

    async def update_chart(self, chart_id, user_id, payload):
        row = await self.get_chart_by_id(chart_id, user_id)
        if not row:
            return None
        row.update(payload)
        return row

    async def list_subgoals(self, chart_id, user_id):
        return sorted(
            [s for s in self.subgoals if s["chart_id"] == chart_id and s["user_id"] == user_id],
            key=lambda x: x["position"],
        )

    async def get_subgoal_by_position(self, chart_id, position, user_id):
        return next(
            (
                s
                for s in self.subgoals
                if s["chart_id"] == chart_id and s["position"] == position and s["user_id"] == user_id
            ),
            None,
        )

    async def get_subgoal_by_id(self, subgoal_id, user_id):
        return next((s for s in self.subgoals if s["id"] == subgoal_id and s["user_id"] == user_id), None)

    async def create_subgoal(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.subgoals.append(row)
        return row

    async def update_subgoal(self, subgoal_id, user_id, payload):
        row = await self.get_subgoal_by_id(subgoal_id, user_id)
        if not row:
            return None
        row.update(payload)
        return row

    async def delete_subgoal(self, subgoal_id, user_id):
        self.subgoals = [s for s in self.subgoals if not (s["id"] == subgoal_id and s["user_id"] == user_id)]
        self.actions = [a for a in self.actions if a["subgoal_id"] != subgoal_id]
        return True

    async def list_actions_for_subgoals(self, subgoal_ids, user_id):
        return sorted(
            [a for a in self.actions if a["subgoal_id"] in subgoal_ids and a["user_id"] == user_id],
            key=lambda x: x["position"],
        )

    async def list_actions_for_subgoal(self, subgoal_id, user_id):
        return await self.list_actions_for_subgoals([subgoal_id], user_id)

    async def get_action_by_position(self, subgoal_id, position, user_id):
        return next(
            (
                a
                for a in self.actions
                if a["subgoal_id"] == subgoal_id and a["position"] == position and a["user_id"] == user_id
            ),
            None,
        )

    async def get_action_by_id(self, action_id, user_id):
        return next((a for a in self.actions if a["id"] == action_id and a["user_id"] == user_id), None)

    async def create_action(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.actions.append(row)
        return row

    async def update_action(self, action_id, user_id, payload):
        row = await self.get_action_by_id(action_id, user_id)
        if not row:
            return None
        row.update(payload)
        return row

    async def delete_action(self, action_id, user_id):
        self.actions = [a for a in self.actions if not (a["id"] == action_id and a["user_id"] == user_id)]
        return True

    async def list_linked_tasks_for_actions(self, action_ids, user_id):
        return [
            t
            for t in self._task_repo.rows
            if t.get("goal_action_id") in action_ids and t["user_id"] == user_id
        ]


def _override_user():
    return AuthenticatedUser(
        id=USER_ID,
        email="user@example.com",
        role="authenticated",
        access_token="fake-token",
    )


def test_goal_lifecycle_and_9x9_chart_progress_rollup():
    task_repo = FakeTaskRepo()
    goal_repo = FakeGoalRepo()
    cat_repo = FakeCategoryRepo()
    chart_repo = FakeChartRepo(task_repo)

    goal_service = GoalService(goal_repo, cat_repo, chart_repo)
    chart_service = ChartService(chart_repo, goal_repo, cat_repo, task_repo)

    app.dependency_overrides[get_current_user] = _override_user
    app.dependency_overrides[get_goal_service] = lambda: goal_service
    app.dependency_overrides[get_chart_service] = lambda: chart_service
    client = TestClient(app)

    try:
        # Reject invalid date range
        bad_dates = client.post(
            "/api/v1/goals",
            json={
                "title": "Invalid goal",
                "start_date": "2026-12-31",
                "target_date": "2026-01-01",
            },
        )
        assert bad_dates.status_code == 422

        # Master Life Chart auto-creates cleanly
        master = client.get("/api/v1/charts/master")
        assert master.status_code == 200
        assert master.json()["chart_type"] == "master"
        assert master.json()["goal_id"] is None
        assert master.json()["unique_entries_count"] == 1

        # Create goal (auto-creates individual 9×9 chart)
        goal_res = client.post(
            "/api/v1/goals",
            json={
                "title": "Become Senior Engineer",
                "category_id": DEFAULT_CAT_ID,
                "priority": "high",
                "start_date": "2026-01-01",
                "target_date": "2026-12-31",
            },
        )
        assert goal_res.status_code == 201
        goal_id = goal_res.json()["id"]
        chart_id = goal_res.json()["chart_id"]
        assert chart_id is not None

        # Reject invalid subgoal position
        bad_pos = client.put(
            f"/api/v1/charts/{chart_id}/subgoals/9",
            json={"title": "Out of bounds"},
        )
        assert bad_pos.status_code == 422

        # Add supporting goal at position 1
        sg_res = client.put(
            f"/api/v1/charts/{chart_id}/subgoals/1",
            json={"title": "System Design", "category_id": DEFAULT_CAT_ID},
        )
        assert sg_res.status_code == 200
        subgoal_id = sg_res.json()["subgoals"][0]["id"]
        assert sg_res.json()["unique_entries_count"] == 2

        # Add 2 actions under subgoal 1 (1 completed, 1 pending -> 50% subgoal -> 6.25% goal)
        client.put(
            f"/api/v1/charts/subgoals/{subgoal_id}/actions/1",
            json={"title": "Read DDIA", "is_completed": True},
        )
        after_two = client.put(
            f"/api/v1/charts/subgoals/{subgoal_id}/actions/2",
            json={"title": "Practice HLD mocks", "is_completed": False},
        )
        assert after_two.status_code == 200
        assert after_two.json()["unique_entries_count"] == 4
        assert after_two.json()["subgoals"][0]["progress_pct"] == 50.0
        assert after_two.json()["progress_pct"] == 6.25

        # Goal row automatically reflects rolled-up progress
        fetched_goal = client.get(f"/api/v1/goals/{goal_id}")
        assert fetched_goal.json()["progress_pct"] == 6.25

        # Convert action 2 into a linked task
        action_2_id = after_two.json()["subgoals"][0]["actions"][1]["id"]
        linked_task = client.post(
            f"/api/v1/charts/actions/{action_2_id}/create-task",
            json={"priority": "high", "estimated_minutes": 60},
        )
        assert linked_task.status_code == 201
        assert linked_task.json()["goal_id"] == goal_id
        assert linked_task.json()["goal_action_id"] == action_2_id
        assert linked_task.json()["source"] == "goal_action"

        # Complete action 2 -> 100% subgoal -> 12.5% goal
        after_complete = client.put(
            f"/api/v1/charts/subgoals/{subgoal_id}/actions/2",
            json={"title": "Practice HLD mocks", "is_completed": True},
        )
        assert after_complete.json()["subgoals"][0]["progress_pct"] == 100.0
        assert after_complete.json()["progress_pct"] == 12.5
        assert after_complete.json()["subgoals"][0]["actions"][1]["linked_task_count"] == 1

        # Deleting action 1 keeps 100% (1/1 remaining completed)
        action_1_id = after_complete.json()["subgoals"][0]["actions"][0]["id"]
        after_del = client.delete(f"/api/v1/charts/actions/{action_1_id}")
        assert after_del.status_code == 200
        assert after_del.json()["subgoals"][0]["progress_pct"] == 100.0
        assert after_del.json()["unique_entries_count"] == 3
    finally:
        app.dependency_overrides.clear()

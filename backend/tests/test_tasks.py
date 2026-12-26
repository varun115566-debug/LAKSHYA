"""Tests for Phase 2 task management business rules and timezone-aware views."""

from datetime import datetime, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.v1.tasks import get_task_service
from app.main import app
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.services.task_service import TaskService, classify_task, compute_task_counts
from zoneinfo import ZoneInfo

USER_ID = str(uuid4())
OTHER_USER_ID = str(uuid4())
DEFAULT_CAT_ID = str(uuid4())
OTHER_CAT_ID = str(uuid4())


class FakeUserRepo:
    def __init__(self, tz: str = "UTC"):
        self.tz = tz

    async def get_profile(self, user_id):
        return {"id": user_id, "timezone": self.tz}


class FakeCategoryRepo:
    def __init__(self):
        self.rows = {
            DEFAULT_CAT_ID: {
                "id": DEFAULT_CAT_ID,
                "user_id": None,
                "name": "Career",
                "is_default": True,
            },
            OTHER_CAT_ID: {
                "id": OTHER_CAT_ID,
                "user_id": OTHER_USER_ID,
                "name": "Private",
                "is_default": False,
            },
        }

    async def get_by_id(self, category_id):
        return self.rows.get(category_id)


class FakeTaskRepo:
    def __init__(self):
        self.rows = []

    async def list_all_for_user(self, user_id):
        return [r for r in self.rows if r["user_id"] == user_id]

    async def get_by_id(self, task_id, user_id):
        for r in self.rows:
            if r["id"] == task_id and r["user_id"] == user_id:
                return r
        return None

    async def create(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.rows.append(row)
        return row

    async def update(self, task_id, user_id, payload):
        for r in self.rows:
            if r["id"] == task_id and r["user_id"] == user_id:
                r.update(payload)
                return r
        return None

    async def delete(self, task_id, user_id):
        for i, r in enumerate(self.rows):
            if r["id"] == task_id and r["user_id"] == user_id:
                del self.rows[i]
                return True
        return False


def _override_user():
    return AuthenticatedUser(
        id=USER_ID,
        email="user@example.com",
        role="authenticated",
        access_token="fake-token",
    )


def test_timezone_classification_asia_kolkata_boundary():
    # 2026-12-26 20:00 UTC is already 2026-12-27 01:30 IST (+05:30)
    now_utc = datetime(2026, 12, 26, 20, 0, tzinfo=timezone.utc)
    ist = ZoneInfo("Asia/Kolkata")

    task_due_ist_today = {
        "status": "pending",
        "due_at": "2026-12-27T04:00:00+00:00",  # 2026-12-27 09:30 IST
    }
    task_due_ist_yesterday = {
        "status": "pending",
        "due_at": "2026-12-26T17:00:00+00:00",  # 2026-12-26 22:30 IST
    }
    task_due_ist_tomorrow = {
        "status": "pending",
        "due_at": "2026-12-28T06:00:00+00:00",  # 2026-12-28 11:30 IST
    }

    assert classify_task(task_due_ist_today, ist, now_utc)["today"] is True
    assert classify_task(task_due_ist_yesterday, ist, now_utc)["overdue"] is True
    assert classify_task(task_due_ist_tomorrow, ist, now_utc)["upcoming"] is True


def test_compute_task_counts_and_daily_completion_pct():
    now_utc = datetime(2026, 12, 26, 12, 0, tzinfo=timezone.utc)
    utc = ZoneInfo("UTC")

    rows = [
        {"status": "completed", "due_at": "2026-12-26T09:00:00+00:00"},
        {"status": "pending", "due_at": "2026-12-26T15:00:00+00:00"},
        {"status": "cancelled", "due_at": "2026-12-26T18:00:00+00:00"},  # excluded from daily %
        {"status": "in_progress", "due_at": "2026-12-25T10:00:00+00:00"},  # overdue
        {"status": "pending", "due_at": "2026-12-28T10:00:00+00:00"},  # upcoming
    ]
    counts = compute_task_counts(rows, utc, now_utc)
    assert counts.today == 1
    assert counts.overdue == 1
    assert counts.upcoming == 1
    assert counts.completed == 1
    assert counts.all == 5
    assert counts.completion_pct == 50.0


def test_tasks_crud_filters_and_isolation():
    task_repo = FakeTaskRepo()
    service = TaskService(
        repo=task_repo,
        user_repo=FakeUserRepo("UTC"),
        category_repo=FakeCategoryRepo(),
    )
    app.dependency_overrides[get_current_user] = _override_user
    app.dependency_overrides[get_task_service] = lambda: service
    client = TestClient(app)

    try:
        # Block using another user's private category
        bad_cat = client.post(
            "/api/v1/tasks",
            json={"title": "Invalid category task", "category_id": OTHER_CAT_ID},
        )
        assert bad_cat.status_code == 403

        # Create task with default category
        today_iso = datetime.now(timezone.utc).isoformat()
        created = client.post(
            "/api/v1/tasks",
            json={
                "title": "Finish Phase 2 tests",
                "description": "Verify CRUD and timezone filtering",
                "category_id": DEFAULT_CAT_ID,
                "priority": "high",
                "due_at": today_iso,
                "estimated_minutes": 45,
            },
        )
        assert created.status_code == 201
        task_id = created.json()["id"]
        assert created.json()["completed_at"] is None

        # Create task with NO goal and NO category
        standalone = client.post(
            "/api/v1/tasks",
            json={"title": "Buy groceries", "priority": "low"},
        )
        assert standalone.status_code == 201
        assert standalone.json()["goal_id"] is None

        # View filtering
        today_list = client.get("/api/v1/tasks?view=today")
        assert today_list.status_code == 200
        assert len(today_list.json()["tasks"]) == 1
        assert today_list.json()["tasks"][0]["id"] == task_id

        # Mark completed -> sets completed_at
        done = client.patch(f"/api/v1/tasks/{task_id}", json={"status": "completed"})
        assert done.status_code == 200
        assert done.json()["completed_at"] is not None

        # Completed view shows it
        completed_list = client.get("/api/v1/tasks?view=completed")
        assert len(completed_list.json()["tasks"]) == 1

        # Reopen -> clears completed_at
        reopened = client.patch(f"/api/v1/tasks/{task_id}", json={"status": "pending"})
        assert reopened.status_code == 200
        assert reopened.json()["completed_at"] is None

        # Clear nullable due_at & category_id
        cleared = client.patch(
            f"/api/v1/tasks/{task_id}",
            json={"due_at": None, "category_id": None},
        )
        assert cleared.status_code == 200
        assert cleared.json()["due_at"] is None
        assert cleared.json()["category_id"] is None

        # Delete
        deleted = client.delete(f"/api/v1/tasks/{task_id}")
        assert deleted.status_code == 204
        missing = client.get(f"/api/v1/tasks/{task_id}")
        assert missing.status_code == 404
    finally:
        app.dependency_overrides.clear()

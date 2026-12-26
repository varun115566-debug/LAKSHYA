"""Tests for Phase 4 recurrence engine, occurrence-based progress rollups, and notes conversion."""

from datetime import date
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.v1.notes import get_note_service
from app.main import app
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.services.note_service import NoteService
from app.services.recurrence_service import (
    compute_occurrence_progress,
    generate_scheduled_dates,
)

USER_ID = str(uuid4())


def test_generate_daily_and_weekly_dates():
    start = date(2026, 12, 20)
    daily = generate_scheduled_dates(
        frequency="daily",
        interval_value=2,
        days_of_week=[],
        start_date=start,
        window_start=date(2026, 12, 20),
        window_end=date(2026, 12, 26),
    )
    assert daily == [
        date(2026, 12, 20),
        date(2026, 12, 22),
        date(2026, 12, 24),
        date(2026, 12, 26),
    ]

    # Weekly on Mon(1), Wed(3), Fri(5) in schema convention (0=Sun..6=Sat)
    weekly = generate_scheduled_dates(
        frequency="weekly",
        interval_value=1,
        days_of_week=[1, 3, 5],
        start_date=date(2026, 12, 21),  # Monday
        window_start=date(2026, 12, 21),
        window_end=date(2026, 12, 27),
    )
    assert weekly == [
        date(2026, 12, 21),  # Mon
        date(2026, 12, 23),  # Wed
        date(2026, 12, 25),  # Fri
    ]


def test_future_and_cancelled_occurrences_excluded_from_progress():
    today = date(2026, 12, 26)
    occurrences = [
        {"scheduled_date": "2026-12-23", "status": "completed"},
        {"scheduled_date": "2026-12-24", "status": "completed"},
        {"scheduled_date": "2026-12-25", "status": "missed"},
        {"scheduled_date": "2026-12-26", "status": "pending"},
        {"scheduled_date": "2026-12-26", "status": "cancelled"},  # excluded
        {"scheduled_date": "2026-12-27", "status": "pending"},  # future -> excluded!
        {"scheduled_date": "2026-12-28", "status": "pending"},  # future -> excluded!
    ]
    completed, missed, eligible, pct = compute_occurrence_progress(occurrences, today)
    assert completed == 2
    assert missed == 1
    assert eligible == 4
    assert pct == 50.0


class _FakeNoteRepo:
    def __init__(self):
        self.rows = []

    async def list_for_user(self, user_id):
        return [r for r in self.rows if r["user_id"] == user_id]

    async def get_by_id(self, note_id, user_id):
        return next((r for r in self.rows if r["id"] == note_id and r["user_id"] == user_id), None)

    async def create(self, payload):
        row = {"id": str(uuid4()), "is_archived": False, "converted_task_id": None, "converted_goal_id": None, **payload}
        self.rows.append(row)
        return row

    async def update(self, note_id, user_id, payload):
        row = await self.get_by_id(note_id, user_id)
        if row:
            row.update(payload)
        return row

    async def delete(self, note_id, user_id):
        self.rows = [r for r in self.rows if r["id"] != note_id]
        return True


class _FakeTaskRepo:
    def __init__(self):
        self.rows = []

    async def create(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.rows.append(row)
        return row


class _FakeGoalRepo:
    def __init__(self):
        self.rows = []

    async def get_by_id(self, goal_id, user_id):
        return next((r for r in self.rows if r["id"] == goal_id and r["user_id"] == user_id), None)

    async def create(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.rows.append(row)
        return row


class _FakeChartRepo:
    def __init__(self):
        self.rows = []

    async def create_chart(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.rows.append(row)
        return row


class _FakeCatRepo:
    async def get_by_id(self, cat_id):
        return None


def test_note_to_task_and_idea_to_goal_conversion():
    note_repo = _FakeNoteRepo()
    task_repo = _FakeTaskRepo()
    goal_repo = _FakeGoalRepo()
    chart_repo = _FakeChartRepo()
    service = NoteService(note_repo, _FakeCatRepo(), task_repo, goal_repo, chart_repo)

    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        id=USER_ID, email="me@example.com", role="authenticated", access_token="t"
    )
    app.dependency_overrides[get_note_service] = lambda: service
    client = TestClient(app)

    try:
        note = client.post(
            "/api/v1/notes",
            json={"note_type": "note", "title": "Refactor auth tests", "content": "Split fixtures"},
        )
        assert note.status_code == 201
        note_id = note.json()["id"]

        converted_task = client.post(f"/api/v1/notes/{note_id}/convert-to-task")
        assert converted_task.status_code == 201
        assert converted_task.json()["source"] == "note"
        assert converted_task.json()["title"] == "Refactor auth tests"

        idea = client.post(
            "/api/v1/notes",
            json={"note_type": "idea", "title": "Run a 10K race", "content": "Train 12 weeks"},
        )
        idea_id = idea.json()["id"]

        converted_goal = client.post(f"/api/v1/notes/{idea_id}/convert-to-goal")
        assert converted_goal.status_code == 201
        assert converted_goal.json()["title"] == "Run a 10K race"
        assert converted_goal.json()["chart_id"] is not None
        assert len(chart_repo.rows) == 1
    finally:
        app.dependency_overrides.clear()

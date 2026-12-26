"""Tests for Phase 6 calendar event aggregation and reminder dispatch logic."""

from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest

from app.schemas.calendar import ReminderCreateRequest
from app.services.calendar_service import CalendarService

USER_ID = str(uuid4())
TASK_ID = str(uuid4())


class _FakeCalRepo:
    def __init__(self):
        self.reminders = []
        self.notifications = []

    async def list_reminders(self, user_id):
        return [r for r in self.reminders if r["user_id"] == user_id]

    async def create_reminder(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.reminders.append(row)
        return row

    async def update_reminder(self, reminder_id, user_id, payload):
        for r in self.reminders:
            if r["id"] == reminder_id:
                r.update(payload)
                return r
        return None

    async def delete_reminder(self, reminder_id, user_id):
        self.reminders = [r for r in self.reminders if r["id"] != reminder_id]
        return True

    async def list_notifications(self, user_id):
        return self.notifications

    async def create_notification(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.notifications.append(row)
        return row

    async def mark_notification_read(self, notification_id, user_id, read_at_iso):
        for n in self.notifications:
            if n["id"] == notification_id:
                n["status"] = "read"
                n["read_at"] = read_at_iso
                return n
        return None


class _FakeTaskRepo:
    async def list_all_for_user(self, user_id):
        return [
            {
                "id": TASK_ID,
                "user_id": user_id,
                "title": "Submit report",
                "due_at": "2026-12-26T10:00:00+00:00",
                "status": "pending",
                "priority": "high",
                "category_id": None,
            }
        ]

    async def get_by_id(self, task_id, user_id):
        return {"id": TASK_ID, "user_id": user_id, "title": "Submit report"} if task_id == TASK_ID else None


class _FakeRecRepo:
    async def list_occurrences(self, user_id):
        return [
            {
                "id": str(uuid4()),
                "user_id": user_id,
                "task_id": TASK_ID,
                "scheduled_date": "2026-12-27",
                "scheduled_at": None,
                "status": "completed",
            }
        ]


class _FakeUserRepo:
    async def get_profile(self, user_id):
        return {"id": user_id, "timezone": "UTC"}


@pytest.mark.asyncio
async def test_calendar_aggregates_tasks_occurrences_and_dispatches_due_reminders():
    cal_repo = _FakeCalRepo()
    service = CalendarService(cal_repo, _FakeTaskRepo(), _FakeRecRepo(), _FakeUserRepo())

    now = datetime(2026, 12, 26, 12, 0, tzinfo=timezone.utc)
    past_rem = await service.create_reminder(
        USER_ID,
        ReminderCreateRequest(
            task_id=TASK_ID,
            reminder_type="due",
            remind_at=now - timedelta(minutes=10),
            message="Submit report now",
        ),
    )
    await service.create_reminder(
        USER_ID,
        ReminderCreateRequest(
            reminder_type="weekly_review",
            remind_at=now + timedelta(days=2),
            message="Sunday weekly review",
        ),
    )

    events_res = await service.get_calendar_events(USER_ID, date(2026, 12, 26), date(2026, 12, 29))
    types = {e.event_type for e in events_res.events}
    assert types == {"task", "occurrence", "reminder"}

    # Dispatch only promotes reminders with remind_at <= now
    dispatch = await service.dispatch_due_reminders(USER_ID, now_utc=now)
    assert dispatch.dispatched_count == 1
    assert dispatch.notifications[0].reminder_id == past_rem.id

    read_log = await service.mark_notification_read(USER_ID, str(dispatch.notifications[0].id))
    assert read_log.status == "read"
    assert read_log.read_at is not None

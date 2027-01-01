"""Tests for free Web Push smart task selection, timezone window matching, and cron auth."""

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import app
from app.services.push_service import (
    format_focus_notification,
    is_in_reminder_window,
    pick_top_priority_urgent_task,
)


def test_pick_top_priority_urgent_task_orders_by_deadline_then_priority():
    tasks = [
        {"title": "Completed urgent", "priority": "high", "status": "completed", "due_at": "2026-12-26T08:00:00+00:00"},
        {"title": "Cancelled urgent", "priority": "high", "status": "cancelled", "due_at": "2026-12-26T08:00:00+00:00"},
        {"title": "Later high", "priority": "high", "status": "pending", "due_at": "2026-12-30T10:00:00+00:00"},
        {"title": "No deadline high", "priority": "high", "status": "pending", "due_at": None},
        {"title": "Soon low", "priority": "low", "status": "pending", "due_at": "2026-12-27T10:00:00+00:00"},
        {"title": "Soon high", "priority": "high", "status": "pending", "due_at": "2026-12-27T10:00:00+00:00"},
    ]
    winner = pick_top_priority_urgent_task(tasks)
    assert winner is not None
    assert winner["title"] == "Soon high"

    title, body = format_focus_notification(winner, "UTC")
    assert title == "Soon high"
    assert "LAKSHYA Focus Reminder" not in title
    assert "High priority" in body


def test_is_in_reminder_window_respects_user_timezone():
    # 03:35 UTC == 09:05 IST (+05:30)
    now_utc = datetime(2026, 12, 27, 3, 35, tzinfo=timezone.utc)
    assert is_in_reminder_window(now_utc, "Asia/Kolkata", "09:00:00", window_minutes=15) is True
    assert is_in_reminder_window(now_utc, "Asia/Kolkata", "09:30:00", window_minutes=15) is False
    assert is_in_reminder_window(now_utc, "UTC", "09:00:00", window_minutes=15) is False


def test_push_config_never_leaks_private_key_and_cron_requires_secret():
    fake_settings = Settings(
        vapid_public_key="PUB_KEY_123",
        vapid_private_key="SUPER_PRIVATE_KEY",
        cron_secret="my-secret-cron-token",
    )
    app.dependency_overrides[get_settings] = lambda: fake_settings
    client = TestClient(app)

    try:
        cfg = client.get("/api/v1/notifications/push/config")
        assert cfg.status_code == 200
        assert cfg.json()["configured"] is True
        assert cfg.json()["vapid_public_key"] == "PUB_KEY_123"
        assert "SUPER_PRIVATE_KEY" not in str(cfg.json())
        assert "my-secret-cron-token" not in str(cfg.json())

        # Missing or wrong cron secret rejected with 401
        no_hdr = client.post("/api/v1/notifications/cron/dispatch")
        assert no_hdr.status_code == 401

        bad_hdr = client.post(
            "/api/v1/notifications/cron/dispatch",
            headers={"X-Cron-Secret": "wrong-token"},
        )
        assert bad_hdr.status_code == 401
    finally:
        app.dependency_overrides.clear()

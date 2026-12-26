"""Pydantic schemas for Calendar, Reminders, Notifications, and FCM Device Tokens (Phase 6)."""

from datetime import date, datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

ReminderType = Literal[
    "upcoming_task", "due", "overdue", "recurring_action", "daily_plan", "weekly_review"
]
NotificationChannel = Literal["in_app", "push", "email"]
ReminderStatus = Literal["scheduled", "sent", "cancelled", "failed"]
NotificationStatus = Literal["sent", "delivered", "read", "failed"]
DevicePlatform = Literal["android", "ios", "web"]


class CalendarEvent(BaseModel):
    id: str
    event_type: Literal["task", "occurrence", "reminder"]
    title: str
    date: date
    time_iso: Optional[datetime] = None
    status: str = "pending"
    priority: Optional[str] = None
    category_id: Optional[UUID] = None
    source_id: UUID


class CalendarRangeResponse(BaseModel):
    start_date: date
    end_date: date
    timezone: str = "UTC"
    events: List[CalendarEvent] = []


class ReminderCreateRequest(BaseModel):
    task_id: Optional[UUID] = None
    task_occurrence_id: Optional[UUID] = None
    reminder_type: ReminderType = "upcoming_task"
    channel: NotificationChannel = "in_app"
    remind_at: datetime
    message: str = Field(default="", max_length=500)


class ReminderResponse(BaseModel):
    id: UUID
    user_id: UUID
    task_id: Optional[UUID] = None
    task_occurrence_id: Optional[UUID] = None
    reminder_type: ReminderType
    channel: NotificationChannel
    remind_at: datetime
    status: ReminderStatus
    message: str = ""
    created_at: Optional[datetime] = None


class NotificationLogResponse(BaseModel):
    id: UUID
    user_id: UUID
    reminder_id: Optional[UUID] = None
    channel: NotificationChannel
    title: str
    body: str = ""
    status: NotificationStatus
    sent_at: Optional[datetime] = None
    read_at: Optional[datetime] = None


class DeviceTokenRegisterRequest(BaseModel):
    token: str = Field(..., min_length=10, max_length=512)
    platform: DevicePlatform
    device_name: str = Field(default="", max_length=120)


class DispatchResultResponse(BaseModel):
    dispatched_count: int = 0
    notifications: List[NotificationLogResponse] = []

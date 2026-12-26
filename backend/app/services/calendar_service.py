"""Service layer for Calendar aggregation, Reminders, and In-App Notifications (Phase 6)."""

from datetime import date, datetime, timezone
from typing import List, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException, status

from app.core.database import SupabaseRequestError
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.recurrence_repository import RecurrenceRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.schemas.calendar import (
    CalendarEvent,
    CalendarRangeResponse,
    DeviceTokenRegisterRequest,
    DispatchResultResponse,
    NotificationLogResponse,
    ReminderCreateRequest,
    ReminderResponse,
)

REMINDER_TITLES = {
    "upcoming_task": "Upcoming task",
    "due": "Task due now",
    "overdue": "Overdue task check-in",
    "recurring_action": "Habit reminder",
    "daily_plan": "Daily plan review",
    "weekly_review": "Weekly review",
}


def _safe_tz(name: Optional[str]) -> ZoneInfo:
    try:
        return ZoneInfo(name or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def _parse_dt(val) -> Optional[datetime]:
    if not val:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    text = str(val).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


class CalendarService:
    def __init__(
        self,
        cal_repo: CalendarRepository,
        task_repo: TaskRepository,
        rec_repo: RecurrenceRepository,
        user_repo: UserRepository,
    ):
        self._cal_repo = cal_repo
        self._task_repo = task_repo
        self._rec_repo = rec_repo
        self._user_repo = user_repo

    async def get_calendar_events(
        self,
        user_id: str,
        start_date: date,
        end_date: date,
    ) -> CalendarRangeResponse:
        if end_date < start_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="end_date must be on or after start_date.",
            )
        try:
            profile = await self._user_repo.get_profile(user_id)
            tz_name = str((profile or {}).get("timezone") or "UTC")
            tz = _safe_tz(tz_name)

            tasks = await self._task_repo.list_all_for_user(user_id)
            occs = await self._rec_repo.list_occurrences(user_id)
            reminders = await self._cal_repo.list_reminders(user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to load calendar: {exc.message}") from exc

        task_map = {str(t["id"]): t for t in tasks}
        events: List[CalendarEvent] = []

        for t in tasks:
            due_dt = _parse_dt(t.get("due_at"))
            if not due_dt:
                continue
            local_date = due_dt.astimezone(tz).date()
            if start_date <= local_date <= end_date:
                events.append(
                    CalendarEvent(
                        id=f"task-{t['id']}",
                        event_type="task",
                        title=t["title"],
                        date=local_date,
                        time_iso=due_dt,
                        status=t.get("status", "pending"),
                        priority=t.get("priority", "medium"),
                        category_id=t.get("category_id"),
                        source_id=t["id"],
                    )
                )

        for occ in occs:
            occ_date = date.fromisoformat(str(occ["scheduled_date"])[:10])
            if start_date <= occ_date <= end_date:
                parent = task_map.get(str(occ["task_id"]))
                events.append(
                    CalendarEvent(
                        id=f"occ-{occ['id']}",
                        event_type="occurrence",
                        title=parent["title"] if parent else "Recurring habit",
                        date=occ_date,
                        time_iso=_parse_dt(occ.get("scheduled_at")),
                        status=occ.get("status", "pending"),
                        priority=parent.get("priority") if parent else None,
                        category_id=parent.get("category_id") if parent else None,
                        source_id=occ["id"],
                    )
                )

        for rem in reminders:
            if rem.get("status") == "cancelled":
                continue
            rem_dt = _parse_dt(rem.get("remind_at"))
            if not rem_dt:
                continue
            rem_date = rem_dt.astimezone(tz).date()
            if start_date <= rem_date <= end_date:
                events.append(
                    CalendarEvent(
                        id=f"rem-{rem['id']}",
                        event_type="reminder",
                        title=rem.get("message") or REMINDER_TITLES.get(rem["reminder_type"], "Reminder"),
                        date=rem_date,
                        time_iso=rem_dt,
                        status=rem.get("status", "scheduled"),
                        source_id=rem["id"],
                    )
                )

        events.sort(key=lambda e: (e.date, e.time_iso or datetime.min.replace(tzinfo=timezone.utc)))
        return CalendarRangeResponse(
            start_date=start_date,
            end_date=end_date,
            timezone=tz_name,
            events=events,
        )

    async def list_reminders(self, user_id: str) -> List[ReminderResponse]:
        try:
            rows = await self._cal_repo.list_reminders(user_id)
            return [ReminderResponse(**r) for r in rows]
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to load reminders: {exc.message}") from exc

    async def create_reminder(
        self,
        user_id: str,
        payload: ReminderCreateRequest,
    ) -> ReminderResponse:
        try:
            if payload.task_id:
                task = await self._task_repo.get_by_id(str(payload.task_id), user_id)
                if not task:
                    raise HTTPException(status_code=404, detail="Task not found.")
            remind_dt = (
                payload.remind_at.replace(tzinfo=timezone.utc)
                if payload.remind_at.tzinfo is None
                else payload.remind_at.astimezone(timezone.utc)
            )
            row = await self._cal_repo.create_reminder(
                {
                    "user_id": user_id,
                    "task_id": str(payload.task_id) if payload.task_id else None,
                    "task_occurrence_id": str(payload.task_occurrence_id)
                    if payload.task_occurrence_id
                    else None,
                    "reminder_type": payload.reminder_type,
                    "channel": payload.channel,
                    "remind_at": remind_dt.isoformat(),
                    "status": "scheduled",
                    "message": payload.message.strip(),
                }
            )
            return ReminderResponse(**row)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to create reminder: {exc.message}") from exc

    async def delete_reminder(self, user_id: str, reminder_id: str) -> None:
        try:
            deleted = await self._cal_repo.delete_reminder(reminder_id, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to delete reminder: {exc.message}") from exc
        if not deleted:
            raise HTTPException(status_code=404, detail="Reminder not found.")

    async def dispatch_due_reminders(
        self,
        user_id: str,
        now_utc: Optional[datetime] = None,
    ) -> DispatchResultResponse:
        """Promote any scheduled reminders whose remind_at <= now into notification_logs."""
        now = now_utc or datetime.now(timezone.utc)
        try:
            reminders = await self._cal_repo.list_reminders(user_id)
            created_logs: List[NotificationLogResponse] = []
            for rem in reminders:
                if rem.get("status") != "scheduled":
                    continue
                rem_dt = _parse_dt(rem.get("remind_at"))
                if not rem_dt or rem_dt > now:
                    continue

                title = REMINDER_TITLES.get(rem.get("reminder_type", ""), "LAKSHYA Reminder")
                body = rem.get("message") or "Check your schedule in LAKSHYA."
                log_row = await self._cal_repo.create_notification(
                    {
                        "user_id": user_id,
                        "reminder_id": rem["id"],
                        "channel": rem.get("channel", "in_app"),
                        "title": title,
                        "body": body,
                        "status": "sent",
                        "sent_at": now.isoformat(),
                    }
                )
                await self._cal_repo.update_reminder(
                    str(rem["id"]),
                    user_id,
                    {"status": "sent"},
                )
                created_logs.append(NotificationLogResponse(**log_row))

            return DispatchResultResponse(
                dispatched_count=len(created_logs),
                notifications=created_logs,
            )
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to dispatch reminders: {exc.message}") from exc

    async def list_notifications(self, user_id: str) -> List[NotificationLogResponse]:
        try:
            rows = await self._cal_repo.list_notifications(user_id)
            return [NotificationLogResponse(**r) for r in rows]
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to load notifications: {exc.message}") from exc

    async def mark_notification_read(
        self,
        user_id: str,
        notification_id: str,
    ) -> NotificationLogResponse:
        try:
            updated = await self._cal_repo.mark_notification_read(
                notification_id,
                user_id,
                datetime.now(timezone.utc).isoformat(),
            )
            if not updated:
                raise HTTPException(status_code=404, detail="Notification not found.")
            return NotificationLogResponse(**updated)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to mark read: {exc.message}") from exc

    async def register_device_token(
        self,
        user_id: str,
        payload: DeviceTokenRegisterRequest,
    ) -> dict:
        try:
            row = await self._cal_repo.upsert_device_token(
                user_id,
                {
                    "token": payload.token.strip(),
                    "platform": payload.platform,
                    "device_name": payload.device_name.strip(),
                    "is_active": True,
                    "last_seen_at": datetime.now(timezone.utc).isoformat(),
                },
            )
            return {"status": "registered", "id": row.get("id"), "platform": payload.platform}
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to register device token: {exc.message}") from exc

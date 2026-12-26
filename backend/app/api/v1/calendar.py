"""Calendar, Reminders, Notifications, and Device Token API routes (Phase 6)."""

from datetime import date
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.database import SupabaseRestClient
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.repositories.calendar_repository import CalendarRepository
from app.repositories.recurrence_repository import RecurrenceRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.schemas.calendar import (
    CalendarRangeResponse,
    DeviceTokenRegisterRequest,
    DispatchResultResponse,
    NotificationLogResponse,
    ReminderCreateRequest,
    ReminderResponse,
)
from app.services.calendar_service import CalendarService

router = APIRouter(prefix="/calendar", tags=["Calendar & Reminders"])


def get_calendar_service(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> CalendarService:
    db = SupabaseRestClient(access_token=current_user.access_token)
    return CalendarService(
        cal_repo=CalendarRepository(db),
        task_repo=TaskRepository(db),
        rec_repo=RecurrenceRepository(db),
        user_repo=UserRepository(db),
    )


@router.get("/events", response_model=CalendarRangeResponse)
async def get_calendar_events(
    start_date: date = Query(...),
    end_date: date = Query(...),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CalendarService = Depends(get_calendar_service),
):
    return await service.get_calendar_events(current_user.id, start_date, end_date)


@router.get("/reminders", response_model=List[ReminderResponse])
async def list_reminders(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CalendarService = Depends(get_calendar_service),
):
    return await service.list_reminders(current_user.id)


@router.post("/reminders", response_model=ReminderResponse, status_code=status.HTTP_201_CREATED)
async def create_reminder(
    payload: ReminderCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CalendarService = Depends(get_calendar_service),
):
    return await service.create_reminder(current_user.id, payload)


@router.delete("/reminders/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_reminder(
    reminder_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CalendarService = Depends(get_calendar_service),
):
    await service.delete_reminder(current_user.id, str(reminder_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/reminders/dispatch", response_model=DispatchResultResponse)
async def dispatch_due_reminders(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CalendarService = Depends(get_calendar_service),
):
    return await service.dispatch_due_reminders(current_user.id)


@router.get("/notifications", response_model=List[NotificationLogResponse])
async def list_notifications(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CalendarService = Depends(get_calendar_service),
):
    return await service.list_notifications(current_user.id)


@router.post("/notifications/{notification_id}/read", response_model=NotificationLogResponse)
async def mark_notification_read(
    notification_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CalendarService = Depends(get_calendar_service),
):
    return await service.mark_notification_read(current_user.id, str(notification_id))


@router.post("/device-tokens", status_code=status.HTTP_201_CREATED)
async def register_device_token(
    payload: DeviceTokenRegisterRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CalendarService = Depends(get_calendar_service),
):
    return await service.register_device_token(current_user.id, payload)

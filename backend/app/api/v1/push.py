"""Web Push (VAPID) notification routes and secret-protected cron dispatcher."""

from datetime import datetime, timezone
import hmac
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.core.config import Settings, get_settings
from app.core.database import SupabaseRequestError, SupabaseRestClient, create_service_role_client
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.services.push_service import (
    _safe_tz,
    dispatch_scheduled_pushes_for_all_users,
    format_focus_notification,
    is_in_reminder_window,
    pick_top_priority_urgent_task,
    send_push_to_user_tokens,
)

router = APIRouter(prefix="/notifications", tags=["Push Notifications"])


@router.get("/push/status")
async def get_my_push_status(
    current_user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
):
    """Return live diagnostic status for the signed-in user's daily smart push schedule."""
    db = SupabaseRestClient(access_token=current_user.access_token, settings=settings)
    user_repo = UserRepository(db)
    task_repo = TaskRepository(db)

    profile = await user_repo.get_profile(current_user.id)
    prefs = await user_repo.get_preferences(current_user.id)
    tasks = await task_repo.list_all_for_user(current_user.id)
    tokens = await db.select(
        "device_tokens",
        params={
            "user_id": f"eq.{current_user.id}",
            "platform": "eq.web",
            "is_active": "eq.true",
            "select": "id",
        },
    )

    tz_name = str((profile or {}).get("timezone") or "UTC")
    tz = _safe_tz(tz_name)
    now_utc = datetime.now(timezone.utc)
    local_now = now_utc.astimezone(tz)
    local_today_start_pg = (
        local_now.replace(hour=0, minute=0, second=0, microsecond=0)
        .astimezone(timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    sent_today_rows = await db.select(
        "notification_logs",
        params={
            "user_id": f"eq.{current_user.id}",
            "channel": "eq.push",
            "reminder_id": "is.null",
            "sent_at": f"gte.{local_today_start_pg}",
            "select": "id,sent_at",
        },
    )

    reminder_time = str((prefs or {}).get("daily_plan_reminder_time") or "")
    top_task = pick_top_priority_urgent_task(tasks)

    return {
        "timezone": tz_name,
        "local_time_now": local_now.strftime("%H:%M"),
        "reminder_time": reminder_time[:5] if reminder_time else "",
        "push_enabled": bool((prefs or {}).get("push_notifications")),
        "active_devices": len(tokens),
        "in_window_now": is_in_reminder_window(now_utc, tz_name, reminder_time, window_minutes=15),
        "sent_today": bool(sent_today_rows),
        "sent_today_at": sent_today_rows[0].get("sent_at") if sent_today_rows else None,
        "top_task_title": top_task.get("title") if top_task else None,
    }


@router.get("/push/config")
async def get_push_config(settings: Settings = Depends(get_settings)):
    """Return public VAPID key (safe for browsers; never exposes private keys)."""
    return {
        "configured": settings.web_push_configured,
        "vapid_public_key": settings.vapid_public_key.strip() if settings.web_push_configured else "",
    }


@router.post("/push/test")
async def send_test_push(
    current_user: AuthenticatedUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
):
    """Send an immediate test push featuring the user's highest-priority shortest-deadline task."""
    if not settings.web_push_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Web Push VAPID keys are not configured on the backend yet.",
        )

    db = SupabaseRestClient(access_token=current_user.access_token, settings=settings)
    task_repo = TaskRepository(db)
    user_repo = UserRepository(db)

    tasks = await task_repo.list_all_for_user(current_user.id)
    profile = await user_repo.get_profile(current_user.id)
    tz_name = str((profile or {}).get("timezone") or "UTC")

    top_task = pick_top_priority_urgent_task(tasks)
    title, body = format_focus_notification(top_task, tz_name)
    sent, failed, last_error = await send_push_to_user_tokens(
        db,
        current_user.id,
        title=title,
        body=body,
        url="/tasks",
        settings=settings,
    )
    if sent == 0:
        if failed > 0:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Push delivery failed: {last_error or 'Unknown push error'}",
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active push subscription found on this account. Click Enable on This Device first.",
        )
    return {"sent": sent, "failed": failed, "title": title, "body": body}


@router.post("/cron/dispatch")
async def cron_dispatch_notifications(
    x_cron_secret: Optional[str] = Header(default=None, alias="X-Cron-Secret"),
    settings: Settings = Depends(get_settings),
):
    """Secret-protected endpoint triggered every 5–10 min by a free cron (e.g. cron-job.org)."""
    expected = settings.cron_secret.strip()
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="CRON_SECRET is not configured on the backend.",
        )
    if not x_cron_secret or not hmac.compare_digest(x_cron_secret.strip(), expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Cron-Secret header.",
        )

    admin_db = create_service_role_client(settings=settings)
    try:
        return await dispatch_scheduled_pushes_for_all_users(admin_db, settings=settings)
    except SupabaseRequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Scheduled dispatch database error ({exc.status_code}): {exc.message}",
        ) from exc

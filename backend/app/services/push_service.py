"""Web Push (VAPID) notification service & smart top-priority task selector.

Features:
- 100% free standards-based Web Push (works on Android Chrome, Desktop, and iPhone iOS 16.4+ PWA).
- Picks the single highest-urgency pending task (earliest deadline first, tie-broken by priority).
- Matches each user's chosen `daily_plan_reminder_time` in their own IANA timezone.
- Deduplicates so each user receives at most ONE smart focus push per local day.
"""

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.config import Settings, get_settings
from app.core.database import SupabaseRestClient

PRIORITY_RANK = {"high": 0, "medium": 1, "low": 2}


def _safe_tz(name: Optional[str]) -> ZoneInfo:
    try:
        return ZoneInfo(name or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


def _parse_iso_dt(value: Any) -> Optional[datetime]:
    if not value:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def pick_top_priority_urgent_task(tasks: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Select the single most urgent pending task.

    Ranking rule:
    1. Exclude `completed` and `cancelled` tasks.
    2. Earliest deadline (`due_at`) comes FIRST (tasks with no deadline go last).
    3. Tie-break by priority: high -> medium -> low.
    """
    active = [t for t in tasks if t.get("status") not in ("completed", "cancelled")]
    if not active:
        return None

    far_future = datetime.max.replace(tzinfo=timezone.utc)

    def sort_key(task: Dict[str, Any]) -> Tuple[datetime, int, str]:
        due_dt = _parse_iso_dt(task.get("due_at")) or far_future
        pri = PRIORITY_RANK.get(str(task.get("priority") or "medium"), 1)
        return (due_dt, pri, str(task.get("title") or ""))

    active.sort(key=sort_key)
    return active[0]


def format_focus_notification(
    task: Optional[Dict[str, Any]],
    tz_name: Optional[str] = "UTC",
) -> Tuple[str, str]:
    """Build push title and body with the TASK TITLE as the bold headline.

    Mobile/desktop OSes always render `title` in bold and `body` in regular weight,
    so placing the task title directly in `title` highlights what needs completion.
    """
    if not task:
        return (
            "All caught up for now",
            "Open LAKSHYA to plan your next priority.",
        )

    task_title = str(task.get("title") or "Untitled task").strip()
    priority = str(task.get("priority") or "medium").capitalize()
    due_dt = _parse_iso_dt(task.get("due_at"))

    if due_dt:
        tz = _safe_tz(tz_name)
        local_due = due_dt.astimezone(tz)
        due_str = local_due.strftime("%b %d, %I:%M %p").replace(" 0", " ")
        now_local = datetime.now(timezone.utc).astimezone(tz)
        prefix = "Overdue" if local_due < now_local else "Due"
        body = f"{priority} priority · {prefix} {due_str}"
    else:
        body = f"{priority} priority · No deadline"

    return (task_title, body)


def is_in_reminder_window(
    now_utc: datetime,
    tz_name: Optional[str],
    reminder_time_str: Optional[str],
    window_minutes: int = 10,
) -> bool:
    """Return True if the user's local clock is within [target, target + window_minutes)."""
    if not reminder_time_str:
        return False
    parts = str(reminder_time_str).strip().split(":")
    if len(parts) < 2:
        return False
    try:
        target_hour = int(parts[0])
        target_minute = int(parts[1])
    except ValueError:
        return False

    tz = _safe_tz(tz_name)
    local_now = now_utc.astimezone(tz)
    now_mins = local_now.hour * 60 + local_now.minute
    target_mins = target_hour * 60 + target_minute

    diff = now_mins - target_mins
    return 0 <= diff < window_minutes


def send_web_push(
    subscription_token_str: str,
    title: str,
    body: str,
    url: str = "/tasks",
    settings: Optional[Settings] = None,
) -> Tuple[bool, Optional[str], bool]:
    """Send a Web Push notification using VAPID keys.

    Returns (success, error_message, should_deactivate_token).
    """
    cfg = settings or get_settings()
    if not cfg.web_push_configured:
        return (False, "VAPID keys are not configured on the backend.", False)

    try:
        subscription_info = json.loads(subscription_token_str)
    except ValueError:
        return (False, "Invalid push subscription JSON.", False)

    if not isinstance(subscription_info, dict) or "endpoint" not in subscription_info:
        return (False, "Push subscription is missing endpoint.", False)

    try:
        from pywebpush import WebPushException, webpush
    except ImportError:
        return (False, "pywebpush is not installed on the backend.", False)

    subject = cfg.vapid_subject.strip() or "mailto:notifications@lakshya.app"
    if not subject.startswith(("mailto:", "https://")):
        subject = f"mailto:{subject}"

    payload = json.dumps({"title": title, "body": body, "url": url})
    try:
        webpush(
            subscription_info=subscription_info,
            data=payload,
            vapid_private_key=cfg.vapid_private_key.strip(),
            vapid_claims={"sub": subject},
            ttl=3600,
        )
        return (True, None, False)
    except WebPushException as exc:
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
        deactivate = status_code in (404, 410)
        return (False, str(exc), deactivate)
    except Exception as exc:
        return (False, str(exc), False)


async def send_push_to_user_tokens(
    db: SupabaseRestClient,
    user_id: str,
    title: str,
    body: str,
    url: str = "/tasks",
    settings: Optional[Settings] = None,
) -> Tuple[int, int, Optional[str]]:
    """Send a Web Push notification to all active web push tokens for a user.

    Returns (sent_count, failed_count, last_error_message).
    """
    tokens = await db.select(
        "device_tokens",
        params={
            "user_id": f"eq.{user_id}",
            "platform": "eq.web",
            "is_active": "eq.true",
            "select": "*",
        },
    )
    if not tokens:
        return 0, 0, None

    sent = 0
    failed = 0
    last_error: Optional[str] = None
    for row in tokens:
        ok, err, deactivate = send_web_push(
            str(row.get("token") or ""),
            title=title,
            body=body,
            url=url,
            settings=settings,
        )
        if ok:
            sent += 1
        else:
            failed += 1
            last_error = err
            if deactivate:
                await db.update(
                    "device_tokens",
                    params={"id": f"eq.{row['id']}", "user_id": f"eq.{user_id}"},
                    payload={"is_active": False},
                )
    return sent, failed, last_error


async def dispatch_scheduled_pushes_for_all_users(
    admin_db: SupabaseRestClient,
    now_utc: Optional[datetime] = None,
    settings: Optional[Settings] = None,
) -> Dict[str, Any]:
    """Cron job: sends smart daily focus push + due scheduled reminders across all opted-in users."""
    now = now_utc or datetime.now(timezone.utc)
    cfg = settings or get_settings()

    prefs_rows = await admin_db.select(
        "user_preferences",
        params={"push_notifications": "eq.true", "select": "*"},
    )
    profiles = await admin_db.select("profiles", params={"select": "id,timezone"})
    tz_by_user = {str(p["id"]): str(p.get("timezone") or "UTC") for p in profiles}

    focus_sent = 0
    reminders_sent = 0
    users_checked = 0
    diagnostics: List[Dict[str, Any]] = []

    now_pg = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for pref in prefs_rows:
        user_id = str(pref["user_id"])
        users_checked += 1
        tz_name = tz_by_user.get(user_id, "UTC")
        tz = _safe_tz(tz_name)
        local_now = now.astimezone(tz)
        local_today_start_pg = (
            local_now.replace(hour=0, minute=0, second=0, microsecond=0)
            .astimezone(timezone.utc)
            .strftime("%Y-%m-%dT%H:%M:%SZ")
        )

        # 1. Smart Daily Focus Push (at user's chosen daily_plan_reminder_time, max 1/day)
        reminder_time = pref.get("daily_plan_reminder_time")
        in_window = is_in_reminder_window(now, tz_name, reminder_time, window_minutes=15)
        diag: Dict[str, Any] = {
            "timezone": tz_name,
            "local_time": local_now.strftime("%H:%M"),
            "reminder_time": str(reminder_time or ""),
            "in_window": in_window,
            "already_sent_today": False,
            "has_active_task": False,
            "push_sent": 0,
            "push_failed": 0,
        }

        if in_window:
            existing_logs = await admin_db.select(
                "notification_logs",
                params={
                    "user_id": f"eq.{user_id}",
                    "channel": "eq.push",
                    "reminder_id": "is.null",
                    "sent_at": f"gte.{local_today_start_pg}",
                    "select": "id",
                },
            )
            if existing_logs:
                diag["already_sent_today"] = True
            else:
                tasks = await admin_db.select(
                    "tasks",
                    params={
                        "user_id": f"eq.{user_id}",
                        "select": "id,title,priority,status,due_at",
                    },
                )
                top_task = pick_top_priority_urgent_task(tasks)
                diag["has_active_task"] = bool(top_task)
                if top_task:
                    title, body = format_focus_notification(top_task, tz_name)
                    sent_count, failed_count, last_err = await send_push_to_user_tokens(
                        admin_db, user_id, title, body, url="/tasks", settings=cfg
                    )
                    diag["push_sent"] = sent_count
                    diag["push_failed"] = failed_count
                    if last_err:
                        diag["last_error"] = last_err
                    if sent_count > 0:
                        await admin_db.insert(
                            "notification_logs",
                            {
                                "user_id": user_id,
                                "channel": "push",
                                "title": title,
                                "body": body,
                                "status": "sent",
                                "sent_at": now_pg,
                            },
                        )
                        focus_sent += 1

        diagnostics.append(diag)

        # 2. Due scheduled reminders for this user
        due_rems = await admin_db.select(
            "reminders",
            params={
                "user_id": f"eq.{user_id}",
                "status": "eq.scheduled",
                "remind_at": f"lte.{now_pg}",
                "select": "*",
            },
        )
        for rem in due_rems:
            title = "LAKSHYA Reminder"
            body = str(rem.get("message") or "Check your schedule in LAKSHYA.")
            sent_count, _failed, _err = await send_push_to_user_tokens(
                admin_db, user_id, title, body, url="/calendar", settings=cfg
            )
            await admin_db.insert(
                "notification_logs",
                {
                    "user_id": user_id,
                    "reminder_id": rem["id"],
                    "channel": "push" if sent_count > 0 else "in_app",
                    "title": title,
                    "body": body,
                    "status": "sent",
                    "sent_at": now_pg,
                },
            )
            await admin_db.update(
                "reminders",
                params={"id": f"eq.{rem['id']}", "user_id": f"eq.{user_id}"},
                payload={"status": "sent"},
            )
            if sent_count > 0:
                reminders_sent += 1

    return {
        "users_checked": users_checked,
        "daily_focus_pushes_sent": focus_sent,
        "reminder_pushes_sent": reminders_sent,
        "timestamp": now_pg,
        "diagnostics": diagnostics,
    }

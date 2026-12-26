"""Repository for reminders, notification logs, and FCM device tokens (Phase 6)."""

from typing import Any, Dict, List, Optional

from app.core.database import SupabaseRestClient


class CalendarRepository:
    def __init__(self, db: SupabaseRestClient):
        self._db = db

    async def list_reminders(self, user_id: str) -> List[Dict[str, Any]]:
        return await self._db.select(
            "reminders",
            params={"user_id": f"eq.{user_id}", "select": "*", "order": "remind_at.asc"},
        )

    async def get_reminder(self, reminder_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        return await self._db.select_one(
            "reminders",
            params={"id": f"eq.{reminder_id}", "user_id": f"eq.{user_id}", "select": "*"},
        )

    async def create_reminder(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("reminders", payload)

    async def update_reminder(
        self,
        reminder_id: str,
        user_id: str,
        payload: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "reminders",
            params={"id": f"eq.{reminder_id}", "user_id": f"eq.{user_id}"},
            payload=payload,
        )

    async def delete_reminder(self, reminder_id: str, user_id: str) -> bool:
        return await self._db.delete(
            "reminders",
            params={"id": f"eq.{reminder_id}", "user_id": f"eq.{user_id}"},
        )

    async def list_notifications(self, user_id: str) -> List[Dict[str, Any]]:
        return await self._db.select(
            "notification_logs",
            params={"user_id": f"eq.{user_id}", "select": "*", "order": "sent_at.desc"},
        )

    async def create_notification(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return await self._db.insert("notification_logs", payload)

    async def mark_notification_read(
        self,
        notification_id: str,
        user_id: str,
        read_at_iso: str,
    ) -> Optional[Dict[str, Any]]:
        return await self._db.update(
            "notification_logs",
            params={"id": f"eq.{notification_id}", "user_id": f"eq.{user_id}"},
            payload={"status": "read", "read_at": read_at_iso},
        )

    async def upsert_device_token(self, user_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        existing = await self._db.select_one(
            "device_tokens",
            params={
                "user_id": f"eq.{user_id}",
                "token": f"eq.{payload['token']}",
                "select": "*",
            },
        )
        if existing:
            return await self._db.update(
                "device_tokens",
                params={"id": f"eq.{existing['id']}", "user_id": f"eq.{user_id}"},
                payload=payload,
            ) or existing
        return await self._db.insert("device_tokens", {"user_id": user_id, **payload})

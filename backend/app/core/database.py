"""Supabase PostgREST client helper.

Forwards the authenticated user's JWT so Supabase Row Level Security (RLS)
enforces per-user isolation directly inside PostgreSQL.
"""

from typing import Any, Dict, List, Optional

import httpx
from fastapi import HTTPException, status

from app.core.config import Settings, get_settings


class SupabaseRequestError(Exception):
    """Raised when a Supabase REST request fails."""

    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class SupabaseRestClient:
    """Thin async wrapper around Supabase PostgREST using the caller's JWT."""

    def __init__(self, access_token: str, settings: Optional[Settings] = None):
        self._settings = settings or get_settings()
        if not self._settings.supabase_configured:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Supabase is not configured. Set SUPABASE_URL and SUPABASE_ANON_KEY in backend/.env.",
            )
        self._base_url = f"{self._settings.normalized_supabase_url}/rest/v1"
        self._headers = {
            "apikey": self._settings.supabase_anon_key,
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        }

    async def _request(
        self,
        method: str,
        table: str,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        prefer: Optional[str] = None,
    ) -> httpx.Response:
        headers = dict(self._headers)
        if prefer:
            headers["Prefer"] = prefer

        url = f"{self._base_url}/{table}"
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.request(
                method=method,
                url=url,
                params=params,
                json=json_body,
                headers=headers,
            )

        if response.status_code >= 400:
            try:
                err_data = response.json()
                message = err_data.get("message") or err_data.get("error") or response.text
            except ValueError:
                message = response.text or "Database request failed"
            raise SupabaseRequestError(status_code=response.status_code, message=message)

        return response

    async def select(
        self,
        table: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        response = await self._request("GET", table, params=params)
        data = response.json()
        return data if isinstance(data, list) else []

    async def select_one(
        self,
        table: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        rows = await self.select(table, params=params)
        return rows[0] if rows else None

    async def count(
        self,
        table: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> int:
        query = dict(params or {})
        query["select"] = "id"
        response = await self._request(
            "GET",
            table,
            params=query,
            prefer="count=exact",
        )
        content_range = response.headers.get("content-range", "")
        if "/" in content_range:
            total = content_range.split("/")[-1]
            if total.isdigit():
                return int(total)
        data = response.json()
        return len(data) if isinstance(data, list) else 0

    async def insert(self, table: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        response = await self._request("POST", table, json_body=payload)
        rows = response.json()
        if isinstance(rows, list) and rows:
            return rows[0]
        return {}

    async def update(
        self,
        table: str,
        params: Dict[str, Any],
        payload: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        response = await self._request("PATCH", table, params=params, json_body=payload)
        rows = response.json()
        if isinstance(rows, list) and rows:
            return rows[0]
        return None

    async def delete(self, table: str, params: Dict[str, Any]) -> bool:
        response = await self._request("DELETE", table, params=params)
        rows = response.json() if response.content else []
        return bool(rows)


def create_service_role_client(settings: Optional[Settings] = None) -> SupabaseRestClient:
    """Backend-only admin client using SUPABASE_SERVICE_ROLE_KEY for scheduled cron jobs.

    Supports both legacy JWT `service_role` keys (eyJ...) and modern Supabase
    Secret API keys (sb_secret_...). NEVER expose this key to frontend code.
    """
    cfg = settings or get_settings()
    secret_key = cfg.supabase_service_role_key.strip()
    if not cfg.supabase_configured or not secret_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "SUPABASE_SERVICE_ROLE_KEY is required on the backend to run scheduled "
                "push notification dispatch across users."
            ),
        )
    client = SupabaseRestClient(access_token=secret_key, settings=cfg)
    client._headers["apikey"] = secret_key
    # Modern sb_secret_* keys are NOT JWTs; PostgREST rejects them in Authorization: Bearer.
    if secret_key.startswith("sb_secret_"):
        client._headers.pop("Authorization", None)
    return client

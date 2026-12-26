"""Backend-only OpenAI Chat Completions client (JSON mode).

Keeps OPENAI_API_KEY strictly on the server; never exposes credentials to the frontend.
"""

import json
from dataclasses import dataclass
from typing import Any, Dict, Optional

import httpx
from fastapi import HTTPException, status

from app.core.config import Settings, get_settings


@dataclass(frozen=True)
class OpenAIJsonResult:
    data: Dict[str, Any]
    raw_text: str
    model: str
    tokens_used: Optional[int]


class OpenAIClient:
    """Thin async client calling OpenAI's official REST API."""

    def __init__(self, settings: Optional[Settings] = None):
        self._settings = settings or get_settings()

    @property
    def is_configured(self) -> bool:
        return bool(self._settings.openai_api_key.strip())

    def ensure_configured(self) -> None:
        if not self.is_configured:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "OpenAI is not configured yet. Add your OPENAI_API_KEY to backend/.env "
                    "and restart the backend server to enable AI features."
                ),
            )

    async def complete_json(
        self,
        system_prompt: str,
        user_payload: Dict[str, Any],
        temperature: float = 0.4,
    ) -> OpenAIJsonResult:
        self.ensure_configured()

        base_url = (self._settings.openai_base_url or "https://api.openai.com/v1").rstrip("/")
        url = f"{base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self._settings.openai_api_key.strip()}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self._settings.openai_model or "gpt-4o-mini",
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_payload, default=str)},
            ],
        }

        try:
            async with httpx.AsyncClient(timeout=45.0) as client:
                response = await client.post(url, headers=headers, json=body)
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Unable to reach OpenAI API: {exc}",
            ) from exc

        if response.status_code >= 400:
            err_msg = response.text
            try:
                err_data = response.json()
                if isinstance(err_data, dict):
                    err_obj = err_data.get("error")
                    if isinstance(err_obj, dict):
                        err_msg = err_obj.get("message") or response.text
                    elif isinstance(err_obj, str):
                        err_msg = err_obj
                elif isinstance(err_data, list) and err_data:
                    first = err_data[0]
                    if isinstance(first, dict) and isinstance(first.get("error"), dict):
                        err_msg = first["error"].get("message") or response.text
            except ValueError:
                err_msg = response.text
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"AI provider error ({response.status_code}): {err_msg}",
            )

        payload = response.json()
        raw_text = payload["choices"][0]["message"]["content"]
        usage = payload.get("usage") or {}
        tokens = usage.get("total_tokens")

        try:
            parsed = json.loads(raw_text)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI returned invalid JSON. Please try again.",
            ) from exc

        return OpenAIJsonResult(
            data=parsed if isinstance(parsed, dict) else {},
            raw_text=raw_text,
            model=str(payload.get("model") or self._settings.openai_model),
            tokens_used=int(tokens) if isinstance(tokens, int) else None,
        )

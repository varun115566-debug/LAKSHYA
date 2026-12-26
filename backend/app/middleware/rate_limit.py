"""Lightweight in-memory per-user daily rate limiter for AI endpoints (Phase 7).

Protects production API billing against accidental loops or abuse (e.g., 100+ customers).
For multi-instance deployments, swap the backing store for Redis.
"""

from collections import defaultdict
from datetime import datetime, timezone
from threading import Lock
from typing import Dict, Tuple

from fastapi import HTTPException, status

_lock = Lock()
_usage: Dict[Tuple[str, str], int] = defaultdict(int)


def enforce_ai_rate_limit(user_id: str, daily_limit: int) -> None:
    """Increment the caller's daily AI counter and raise HTTP 429 if exceeded."""
    if daily_limit <= 0:
        return
    today_key = datetime.now(timezone.utc).date().isoformat()
    bucket = (user_id, today_key)

    with _lock:
        current = _usage[bucket]
        if current >= daily_limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Daily AI request limit ({daily_limit}) reached for your account. "
                    "Please try again tomorrow."
                ),
            )
        _usage[bucket] = current + 1


def reset_rate_limits_for_tests() -> None:
    """Clear in-memory counters (used by unit tests)."""
    with _lock:
        _usage.clear()

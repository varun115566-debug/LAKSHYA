"""Tests for Phase 7 HTTP security headers and per-user daily AI rate limiting."""

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.middleware.rate_limit import enforce_ai_rate_limit, reset_rate_limits_for_tests


def test_security_headers_present_on_responses():
    client = TestClient(app)
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert res.headers["referrer-policy"] == "strict-origin-when-cross-origin"


def test_ai_daily_rate_limit_enforced_per_user():
    reset_rate_limits_for_tests()
    enforce_ai_rate_limit("user-a", daily_limit=2)
    enforce_ai_rate_limit("user-a", daily_limit=2)

    with pytest.raises(HTTPException) as exc:
        enforce_ai_rate_limit("user-a", daily_limit=2)
    assert exc.value.status_code == 429

    # Different user has an independent quota
    enforce_ai_rate_limit("user-b", daily_limit=2)
    reset_rate_limits_for_tests()

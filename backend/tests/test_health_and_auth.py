"""Tests for health endpoint and Supabase JWT authentication."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import app

TEST_JWT_SECRET = "test-only-super-secret-jwt-key-minimum-32-chars"


def _make_settings() -> Settings:
    return Settings(
        supabase_url="https://example.supabase.co",
        supabase_anon_key="test-anon-key",
        supabase_jwt_secret=TEST_JWT_SECRET,
    )


def _make_token(sub: str, expired: bool = False, audience: str = "authenticated", secret: str = TEST_JWT_SECRET) -> str:
    now = datetime.now(timezone.utc)
    exp = now - timedelta(minutes=5) if expired else now + timedelta(minutes=30)
    payload = {
        "sub": sub,
        "email": "user@example.com",
        "role": "authenticated",
        "aud": audience,
        "exp": int(exp.timestamp()),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def test_health_check_does_not_leak_secrets():
    app.dependency_overrides[get_settings] = _make_settings
    client = TestClient(app)
    res = client.get("/api/v1/health")
    app.dependency_overrides.clear()

    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["supabase_configured"] is True
    assert "test-anon-key" not in str(body)
    assert TEST_JWT_SECRET not in str(body)


def test_protected_route_requires_bearer_token():
    client = TestClient(app)
    res = client.get("/api/v1/me")
    assert res.status_code == 401


def test_protected_route_rejects_expired_token():
    app.dependency_overrides[get_settings] = _make_settings
    client = TestClient(app)
    token = _make_token(str(uuid4()), expired=True)
    res = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    app.dependency_overrides.clear()
    assert res.status_code == 401


def test_protected_route_rejects_wrong_signature():
    app.dependency_overrides[get_settings] = _make_settings
    client = TestClient(app)
    token = _make_token(str(uuid4()), secret="wrong-secret-key-at-least-32-characters")
    res = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    app.dependency_overrides.clear()
    assert res.status_code == 401


def test_protected_route_rejects_invalid_audience():
    app.dependency_overrides[get_settings] = _make_settings
    client = TestClient(app)
    token = _make_token(str(uuid4()), audience="anon")
    res = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    app.dependency_overrides.clear()
    assert res.status_code == 401

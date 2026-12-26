"""Tests for user profile, preferences, and category business rules."""

from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.v1.categories import get_category_service
from app.api.v1.me import get_user_service
from app.main import app
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.services.category_service import CategoryService
from app.services.user_service import UserService

USER_ID = str(uuid4())
OTHER_USER_ID = str(uuid4())
DEFAULT_CAT_ID = str(uuid4())
CUSTOM_CAT_ID = str(uuid4())
PREF_ID = str(uuid4())


class FakeUserRepo:
    def __init__(self):
        self.profile = {
            "id": USER_ID,
            "email": "me@example.com",
            "full_name": "Varun",
            "avatar_url": None,
            "timezone": "Asia/Kolkata",
            "bio": "",
        }
        self.preferences = {
            "id": PREF_ID,
            "user_id": USER_ID,
            "theme": "light",
            "week_starts_on": 1,
            "daily_plan_reminder_time": "08:00:00",
            "weekly_review_day": 0,
            "weekly_review_time": "18:00:00",
            "email_notifications": True,
            "push_notifications": True,
            "in_app_notifications": True,
            "ai_suggestions_enabled": True,
            "onboarding_completed": False,
        }

    async def ensure_profile(self, user_id, email):
        return self.profile

    async def ensure_preferences(self, user_id):
        return self.preferences

    async def get_workspace_counts(self, user_id):
        return {"categories": 9, "goals": 0, "tasks": 0}

    async def update_profile(self, user_id, updates):
        self.profile.update(updates)
        return self.profile

    async def update_preferences(self, user_id, updates):
        self.preferences.update(updates)
        return self.preferences


class FakeCategoryRepo:
    def __init__(self):
        self.rows = [
            {
                "id": DEFAULT_CAT_ID,
                "user_id": None,
                "name": "Career",
                "slug": "career",
                "color": "#4F46E5",
                "icon": "briefcase",
                "is_default": True,
                "sort_order": 1,
            },
            {
                "id": CUSTOM_CAT_ID,
                "user_id": USER_ID,
                "name": "Side Projects",
                "slug": "side-projects",
                "color": "#10B981",
                "icon": "rocket",
                "is_default": False,
                "sort_order": 100,
            },
        ]

    async def list_visible(self):
        return self.rows

    async def get_by_id(self, category_id):
        for row in self.rows:
            if row["id"] == category_id:
                return row
        return None

    async def create(self, payload):
        created = {"id": str(uuid4()), **payload}
        self.rows.append(created)
        return created

    async def delete_own(self, category_id, user_id):
        for i, row in enumerate(self.rows):
            if row["id"] == category_id and row["user_id"] == user_id and not row["is_default"]:
                del self.rows[i]
                return True
        return False


def _override_user():
    return AuthenticatedUser(
        id=USER_ID,
        email="me@example.com",
        role="authenticated",
        access_token="fake-token",
    )


def test_get_me_and_update_profile_and_preferences():
    user_repo = FakeUserRepo()
    app.dependency_overrides[get_current_user] = _override_user
    app.dependency_overrides[get_user_service] = lambda: UserService(user_repo)
    client = TestClient(app)

    try:
        res = client.get("/api/v1/me")
        assert res.status_code == 200
        assert res.json()["profile"]["email"] == "me@example.com"
        assert res.json()["counts"]["categories"] == 9

        # Invalid timezone rejected
        bad_tz = client.patch("/api/v1/me/profile", json={"timezone": "Not/AZone"})
        assert bad_tz.status_code == 422

        # Valid update
        ok_profile = client.patch(
            "/api/v1/me/profile",
            json={"full_name": "  Asha Rao  ", "timezone": "UTC"},
        )
        assert ok_profile.status_code == 200
        assert ok_profile.json()["full_name"] == "Asha Rao"

        ok_prefs = client.patch(
            "/api/v1/me/preferences",
            json={"theme": "dark", "onboarding_completed": True},
        )
        assert ok_prefs.status_code == 200
        assert ok_prefs.json()["theme"] == "dark"
        assert ok_prefs.json()["onboarding_completed"] is True
    finally:
        app.dependency_overrides.clear()


def test_category_rules_block_deleting_defaults_and_other_users():
    cat_repo = FakeCategoryRepo()
    cat_repo.rows.append(
        {
            "id": str(uuid4()),
            "user_id": OTHER_USER_ID,
            "name": "Other User Cat",
            "slug": "other-user-cat",
            "color": "#000000",
            "icon": "lock",
            "is_default": False,
            "sort_order": 100,
        }
    )
    other_cat_id = cat_repo.rows[-1]["id"]

    app.dependency_overrides[get_current_user] = _override_user
    app.dependency_overrides[get_category_service] = lambda: CategoryService(cat_repo)
    client = TestClient(app)

    try:
        # List categories
        listed = client.get("/api/v1/categories")
        assert listed.status_code == 200
        assert len(listed.json()) == 3

        # Create custom category
        created = client.post(
            "/api/v1/categories",
            json={"name": "Reading List", "color": "#0ea5e9", "icon": "book"},
        )
        assert created.status_code == 201
        assert created.json()["slug"] == "reading-list"
        assert created.json()["user_id"] == USER_ID
        assert created.json()["color"] == "#0EA5E9"

        # Block deleting default category
        del_default = client.delete(f"/api/v1/categories/{DEFAULT_CAT_ID}")
        assert del_default.status_code == 403

        # Block deleting another user's category
        del_other = client.delete(f"/api/v1/categories/{other_cat_id}")
        assert del_other.status_code == 403

        # Allow deleting own custom category
        del_own = client.delete(f"/api/v1/categories/{CUSTOM_CAT_ID}")
        assert del_own.status_code == 204
    finally:
        app.dependency_overrides.clear()

"""Tests for Phase 5 AI features, unconfigured-key guard, and strict approval workflows."""

from uuid import uuid4

from fastapi.testclient import TestClient

from app.ai.openai_client import OpenAIClient, OpenAIJsonResult
from app.api.v1.ai import get_ai_service
from app.core.config import Settings
from app.main import app
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.services.ai_service import AIService

USER_ID = str(uuid4())
TASK_ID = str(uuid4())


class _FakeAIRepo:
    def __init__(self):
        self.interactions = []
        self.plans = []
        self.items = []
        self.logs = []
        self.recoveries = []

    async def create_interaction(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.interactions.append(row)
        return row

    async def update_interaction(self, interaction_id, user_id, payload):
        for r in self.interactions:
            if r["id"] == interaction_id:
                r.update(payload)
                return r
        return None

    async def get_daily_plan_by_date(self, user_id, plan_date_iso):
        return next(
            (p for p in self.plans if p["user_id"] == user_id and p["plan_date"] == plan_date_iso),
            None,
        )

    async def get_daily_plan_by_id(self, plan_id, user_id):
        return next((p for p in self.plans if p["id"] == plan_id and p["user_id"] == user_id), None)

    async def create_daily_plan(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.plans.append(row)
        return row

    async def update_daily_plan(self, plan_id, user_id, payload):
        p = await self.get_daily_plan_by_id(plan_id, user_id)
        if p:
            p.update(payload)
        return p

    async def list_plan_items(self, plan_id, user_id):
        return sorted(
            [i for i in self.items if i["daily_plan_id"] == plan_id],
            key=lambda x: x["sort_order"],
        )

    async def replace_plan_items(self, plan_id, user_id, items):
        self.items = [i for i in self.items if i["daily_plan_id"] != plan_id]
        created = []
        for idx, item in enumerate(items):
            row = {"id": str(uuid4()), "user_id": user_id, "daily_plan_id": plan_id, "sort_order": idx, **item}
            self.items.append(row)
            created.append(row)
        return created

    async def list_accountability_logs(self, user_id):
        return [l for l in self.logs if l["user_id"] == user_id]

    async def create_accountability_log(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.logs.append(row)
        return row

    async def list_recovery_plans(self, user_id):
        return [r for r in self.recoveries if r["user_id"] == user_id]

    async def get_recovery_plan(self, recovery_id, user_id):
        return next((r for r in self.recoveries if r["id"] == recovery_id), None)

    async def create_recovery_plan(self, payload):
        row = {"id": str(uuid4()), **payload}
        self.recoveries.append(row)
        return row

    async def update_recovery_plan(self, recovery_id, user_id, payload):
        r = await self.get_recovery_plan(recovery_id, user_id)
        if r:
            r.update(payload)
        return r


class _FakeTaskRepo:
    def __init__(self):
        self.rows = [
            {
                "id": TASK_ID,
                "user_id": USER_ID,
                "title": "Write API docs",
                "priority": "high",
                "status": "pending",
                "due_at": None,
                "estimated_minutes": 45,
                "goal_id": None,
            }
        ]

    async def list_all_for_user(self, user_id):
        return self.rows

    async def get_by_id(self, task_id, user_id):
        return next((r for r in self.rows if r["id"] == task_id), None)


class _FakeGoalRepo:
    async def list_for_user(self, user_id):
        return []

    async def get_by_id(self, goal_id, user_id):
        return None


class _FakeCatRepo:
    async def list_visible(self):
        return [{"id": str(uuid4()), "name": "Career"}]


class _FakeUserRepo:
    async def get_profile(self, user_id):
        return {"id": user_id, "timezone": "UTC"}


class _FakeRecRepo:
    pass


class _StubOpenAIClient:
    is_configured = True

    async def complete_json(self, system_prompt, user_payload, temperature=0.4):
        if "daily plan" in system_prompt.lower():
            return OpenAIJsonResult(
                data={
                    "summary": "Focused day with one high-priority block.",
                    "items": [
                        {
                            "task_id": TASK_ID,
                            "title": "Write API docs",
                            "duration_minutes": 45,
                            "priority": "high",
                            "notes": "Start fresh in the morning.",
                        }
                    ],
                },
                raw_text="{}",
                model="gpt-4o-mini",
                tokens_used=120,
            )
        if "accountability" in system_prompt.lower():
            return OpenAIJsonResult(
                data={
                    "encouragement": "It happens — momentum matters more than perfection.",
                    "pattern_insight": None,
                    "recommendation": "Split this into a 15-minute starter block.",
                    "recovery_plan_title": "15-minute starter block",
                    "proposed_changes": {"suggested_minutes": 15},
                },
                raw_text="{}",
                model="gpt-4o-mini",
                tokens_used=90,
            )
        return OpenAIJsonResult(
            data={
                "title": "Submit tax form",
                "priority": "high",
                "estimated_minutes": 30,
                "suggested_category": "Finance",
            },
            raw_text="{}",
            model="gpt-4o-mini",
            tokens_used=60,
        )


def _override_user():
    return AuthenticatedUser(
        id=USER_ID, email="me@example.com", role="authenticated", access_token="tok"
    )


def test_unconfigured_openai_returns_503_without_leaking_keys():
    ai_repo = _FakeAIRepo()
    unconfigured = OpenAIClient(settings=Settings(openai_api_key=""))
    service = AIService(
        ai_repo, _FakeTaskRepo(), _FakeGoalRepo(), _FakeCatRepo(), _FakeUserRepo(), _FakeRecRepo(),
        openai_client=unconfigured,
    )
    app.dependency_overrides[get_current_user] = _override_user
    app.dependency_overrides[get_ai_service] = lambda: service
    client = TestClient(app)

    try:
        st = client.get("/api/v1/ai/status")
        assert st.status_code == 200
        assert st.json()["openai_configured"] is False

        res = client.post("/api/v1/ai/daily-plan/generate", json={"available_minutes": 180})
        assert res.status_code == 503
        assert "OPENAI_API_KEY" in res.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_daily_plan_and_recovery_require_explicit_user_approval():
    ai_repo = _FakeAIRepo()
    service = AIService(
        ai_repo, _FakeTaskRepo(), _FakeGoalRepo(), _FakeCatRepo(), _FakeUserRepo(), _FakeRecRepo(),
        openai_client=_StubOpenAIClient(),
    )
    app.dependency_overrides[get_current_user] = _override_user
    app.dependency_overrides[get_ai_service] = lambda: service
    client = TestClient(app)

    try:
        # 1. Generate plan -> MUST be draft + pending approval
        gen = client.post("/api/v1/ai/daily-plan/generate", json={"available_minutes": 180})
        assert gen.status_code == 200
        plan_id = gen.json()["id"]
        assert gen.json()["status"] == "draft"
        assert gen.json()["approved_at"] is None
        assert ai_repo.interactions[0]["approval_status"] == "pending"

        # 2. User edits draft -> remains draft
        edited = client.put(
            f"/api/v1/ai/daily-plan/{plan_id}/draft",
            json={"items": [{"task_id": TASK_ID, "title": "Write API docs (part 1)", "duration_minutes": 25, "priority": "high", "included": True}]},
        )
        assert edited.status_code == 200
        assert edited.json()["status"] == "draft"

        # 3. Explicit user approval transitions to approved
        approved = client.post(f"/api/v1/ai/daily-plan/{plan_id}/approve")
        assert approved.status_code == 200
        assert approved.json()["status"] == "approved"
        assert approved.json()["approved_at"] is not None
        assert ai_repo.interactions[0]["approval_status"] == "approved"

        # 4. NL parse does NOT silently create a task
        parsed = client.post("/api/v1/ai/parse-task", json={"text": "Submit tax form tomorrow"})
        assert parsed.status_code == 200
        assert parsed.json()["title"] == "Submit tax form"

        # 5. Accountability check-in creates a PROPOSED recovery plan requiring decision
        chk = client.post(
            "/api/v1/ai/accountability/check-in",
            json={"task_id": TASK_ID, "reason_code": "too_busy", "reason_details": "Back-to-back calls"},
        )
        assert chk.status_code == 200
        recovery_id = chk.json()["recovery_plan"]["id"]
        assert chk.json()["recovery_plan"]["status"] == "proposed"

        decided = client.post(f"/api/v1/ai/recovery/{recovery_id}/decide", json={"decision": "approved"})
        assert decided.status_code == 200
        assert decided.json()["status"] == "approved"
        assert decided.json()["approved_at"] is not None
    finally:
        app.dependency_overrides.clear()

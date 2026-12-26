"""Business logic for Phase 5 AI features with strict user-approval gates.

Safety & Product Guarantees:
- All OpenAI calls happen exclusively through OpenAIClient on the backend.
- AI Daily Plans are ALWAYS created as 'draft' with approval_status='pending'.
- Only explicit approve_daily_plan() transitions a plan to 'approved'.
- NL Task Parsing & Goal Breakdown return suggestions only — never auto-mutate user data.
- Accountability check-ins are empathetic and non-judgmental; recovery plans start 'proposed'.
"""

from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException, status

from app.ai.openai_client import OpenAIClient
from app.ai.prompts.templates import (
    ACCOUNTABILITY_SYSTEM_PROMPT,
    ASSISTANT_SYSTEM_PROMPT,
    DAILY_PLANNER_SYSTEM_PROMPT,
    GOAL_BREAKDOWN_SYSTEM_PROMPT,
    NL_TASK_SYSTEM_PROMPT,
)
from app.core.config import get_settings
from app.core.database import SupabaseRequestError
from app.repositories.ai_repository import AIRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.recurrence_repository import RecurrenceRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.schemas.ai import (
    AIStatusResponse,
    AccountabilityCheckInRequest,
    AccountabilityLogResponse,
    AssistantQueryRequest,
    AssistantQueryResponse,
    DailyPlanItemResponse,
    DailyPlanResponse,
    GenerateDailyPlanRequest,
    GoalBreakdownRequest,
    GoalBreakdownResponse,
    ParseTaskRequest,
    ParsedTaskSuggestion,
    RecoveryDecisionRequest,
    RecoveryPlanResponse,
    SaveDailyPlanDraftRequest,
    SubgoalBreakdownSuggestion,
)


def _safe_tz(tz_name: Optional[str]) -> ZoneInfo:
    try:
        return ZoneInfo(tz_name or "UTC")
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo("UTC")


class AIService:
    def __init__(
        self,
        ai_repo: AIRepository,
        task_repo: TaskRepository,
        goal_repo: GoalRepository,
        category_repo: CategoryRepository,
        user_repo: UserRepository,
        rec_repo: RecurrenceRepository,
        openai_client: Optional[OpenAIClient] = None,
    ):
        self._ai_repo = ai_repo
        self._task_repo = task_repo
        self._goal_repo = goal_repo
        self._category_repo = category_repo
        self._user_repo = user_repo
        self._rec_repo = rec_repo
        self._openai = openai_client or OpenAIClient()

    def get_status(self) -> AIStatusResponse:
        settings = get_settings()
        return AIStatusResponse(
            openai_configured=self._openai.is_configured,
            model=settings.openai_model or "gpt-4o-mini",
        )

    async def _get_user_tz_and_today(self, user_id: str) -> tuple[str, date]:
        profile = await self._user_repo.get_profile(user_id)
        tz_name = str((profile or {}).get("timezone") or "UTC")
        today_local = datetime.now(timezone.utc).astimezone(_safe_tz(tz_name)).date()
        return tz_name, today_local

    async def _hydrate_plan(self, plan_row: Dict[str, Any], user_id: str) -> DailyPlanResponse:
        items = await self._ai_repo.list_plan_items(str(plan_row["id"]), user_id)
        return DailyPlanResponse(
            **plan_row,
            items=[DailyPlanItemResponse(**item) for item in items],
        )

    async def get_daily_plan(self, user_id: str, plan_date: Optional[date] = None) -> Optional[DailyPlanResponse]:
        try:
            _tz_name, today_local = await self._get_user_tz_and_today(user_id)
            target_date = plan_date or today_local
            plan = await self._ai_repo.get_daily_plan_by_date(user_id, target_date.isoformat())
            if not plan:
                return None
            return await self._hydrate_plan(plan, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to load daily plan: {exc.message}") from exc

    async def generate_daily_plan(
        self,
        user_id: str,
        payload: GenerateDailyPlanRequest,
    ) -> DailyPlanResponse:
        try:
            tz_name, today_local = await self._get_user_tz_and_today(user_id)
            target_date = payload.plan_date or today_local
            tasks = await self._task_repo.list_all_for_user(user_id)
            goals = await self._goal_repo.list_for_user(user_id)

            active_tasks = [
                {
                    "id": str(t["id"]),
                    "title": t["title"],
                    "priority": t.get("priority", "medium"),
                    "status": t.get("status", "pending"),
                    "due_at": t.get("due_at"),
                    "estimated_minutes": t.get("estimated_minutes") or 30,
                }
                for t in tasks
                if t.get("status") not in ("completed", "cancelled")
            ]
            active_goals = [
                {"title": g["title"], "progress_pct": g.get("progress_pct", 0)}
                for g in goals
                if g.get("status") == "active"
            ]

            context = {
                "plan_date": target_date.isoformat(),
                "user_timezone": tz_name,
                "available_minutes": payload.available_minutes,
                "active_tasks": active_tasks[:40],
                "active_goals": active_goals[:10],
            }

            result = await self._openai.complete_json(DAILY_PLANNER_SYSTEM_PROMPT, context)
            summary = str(result.data.get("summary") or "Proposed daily plan ready for your review.")
            raw_items = result.data.get("items") or []

            interaction = await self._ai_repo.create_interaction(
                {
                    "user_id": user_id,
                    "feature": "daily_planner",
                    "prompt_text": f"Generate plan for {target_date.isoformat()} ({payload.available_minutes} min)",
                    "response_text": summary,
                    "structured_output": result.data,
                    "requires_approval": True,
                    "approval_status": "pending",
                    "model_name": result.model,
                    "tokens_used": result.tokens_used,
                }
            )

            existing_plan = await self._ai_repo.get_daily_plan_by_date(user_id, target_date.isoformat())
            plan_data = {
                "status": "draft",
                "available_minutes": payload.available_minutes,
                "ai_summary": summary,
                "ai_interaction_id": interaction["id"],
                "approved_at": None,
            }
            if existing_plan:
                plan = await self._ai_repo.update_daily_plan(str(existing_plan["id"]), user_id, plan_data)
            else:
                plan = await self._ai_repo.create_daily_plan(
                    {
                        "user_id": user_id,
                        "plan_date": target_date.isoformat(),
                        **plan_data,
                    }
                )

            valid_task_ids = {str(t["id"]) for t in tasks}
            items_to_save: List[Dict[str, Any]] = []
            for raw in raw_items[:20]:
                tid = raw.get("task_id")
                tid_clean = str(tid) if tid and str(tid) in valid_task_ids else None
                pri = raw.get("priority", "medium")
                if pri not in ("high", "medium", "low"):
                    pri = "medium"
                dur = raw.get("duration_minutes")
                try:
                    dur_int = max(5, min(480, int(dur))) if dur is not None else 30
                except (ValueError, TypeError):
                    dur_int = 30
                title = str(raw.get("title") or "").strip()[:200]
                if not title:
                    continue
                items_to_save.append(
                    {
                        "task_id": tid_clean,
                        "title": title,
                        "duration_minutes": dur_int,
                        "priority": pri,
                        "included": True,
                        "completed": False,
                        "notes": str(raw.get("notes") or "")[:500],
                    }
                )

            await self._ai_repo.replace_plan_items(str(plan["id"]), user_id, items_to_save)
            return await self._hydrate_plan(plan, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to generate daily plan: {exc.message}") from exc

    async def save_daily_plan_draft(
        self,
        user_id: str,
        plan_id: str,
        payload: SaveDailyPlanDraftRequest,
    ) -> DailyPlanResponse:
        try:
            plan = await self._ai_repo.get_daily_plan_by_id(plan_id, user_id)
            if not plan:
                raise HTTPException(status_code=404, detail="Daily plan not found.")

            items = [
                {
                    "task_id": str(item.task_id) if item.task_id else None,
                    "title": item.title.strip(),
                    "duration_minutes": item.duration_minutes,
                    "priority": item.priority,
                    "included": item.included,
                    "completed": False,
                    "notes": item.notes,
                }
                for item in payload.items
            ]
            await self._ai_repo.replace_plan_items(plan_id, user_id, items)
            updated = await self._ai_repo.update_daily_plan(
                plan_id,
                user_id,
                {"status": "draft", "approved_at": None},
            )
            return await self._hydrate_plan(updated or plan, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to save draft plan: {exc.message}") from exc

    async def approve_daily_plan(self, user_id: str, plan_id: str) -> DailyPlanResponse:
        try:
            plan = await self._ai_repo.get_daily_plan_by_id(plan_id, user_id)
            if not plan:
                raise HTTPException(status_code=404, detail="Daily plan not found.")

            approved_at = datetime.now(timezone.utc).isoformat()
            updated = await self._ai_repo.update_daily_plan(
                plan_id,
                user_id,
                {"status": "approved", "approved_at": approved_at},
            )
            if plan.get("ai_interaction_id"):
                await self._ai_repo.update_interaction(
                    str(plan["ai_interaction_id"]),
                    user_id,
                    {"approval_status": "approved"},
                )
            return await self._hydrate_plan(updated or plan, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to approve plan: {exc.message}") from exc

    async def parse_task_nl(self, user_id: str, payload: ParseTaskRequest) -> ParsedTaskSuggestion:
        try:
            tz_name, _today = await self._get_user_tz_and_today(user_id)
            categories = await self._category_repo.list_visible()
            cat_names = [c["name"] for c in categories]

            result = await self._openai.complete_json(
                NL_TASK_SYSTEM_PROMPT,
                {
                    "text": payload.text,
                    "user_timezone": tz_name,
                    "current_datetime_utc": datetime.now(timezone.utc).isoformat(),
                    "available_categories": cat_names,
                },
            )
            await self._ai_repo.create_interaction(
                {
                    "user_id": user_id,
                    "feature": "nl_task",
                    "prompt_text": payload.text,
                    "response_text": str(result.data.get("title") or ""),
                    "structured_output": result.data,
                    "requires_approval": True,
                    "approval_status": "pending",
                    "model_name": result.model,
                    "tokens_used": result.tokens_used,
                }
            )

            suggested_name = result.data.get("suggested_category")
            matched_cat_id = None
            if suggested_name:
                for c in categories:
                    if c["name"].lower() == str(suggested_name).strip().lower():
                        matched_cat_id = c["id"]
                        break

            pri = result.data.get("priority", "medium")
            if pri not in ("high", "medium", "low"):
                pri = "medium"

            due_at = result.data.get("due_at")
            parsed_due = None
            if due_at:
                try:
                    dt_str = str(due_at).replace("Z", "+00:00")
                    parsed_due = datetime.fromisoformat(dt_str)
                except ValueError:
                    parsed_due = None

            return ParsedTaskSuggestion(
                title=str(result.data.get("title") or payload.text).strip()[:200],
                description=str(result.data.get("description") or "").strip(),
                priority=pri,
                due_at=parsed_due,
                estimated_minutes=result.data.get("estimated_minutes")
                if isinstance(result.data.get("estimated_minutes"), int)
                else None,
                suggested_category=suggested_name,
                category_id=matched_cat_id,
            )
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to parse task: {exc.message}") from exc

    async def suggest_goal_breakdown(
        self,
        user_id: str,
        payload: GoalBreakdownRequest,
    ) -> GoalBreakdownResponse:
        goal_title = (payload.goal_title or "").strip()
        goal_desc = ""
        try:
            if payload.goal_id:
                goal = await self._goal_repo.get_by_id(str(payload.goal_id), user_id)
                if not goal:
                    raise HTTPException(status_code=404, detail="Goal not found.")
                goal_title = goal["title"]
                goal_desc = goal.get("description") or ""
            if not goal_title:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Provide either a goal_id or a goal_title.",
                )

            result = await self._openai.complete_json(
                GOAL_BREAKDOWN_SYSTEM_PROMPT,
                {"goal_title": goal_title, "goal_description": goal_desc},
            )
            interaction = await self._ai_repo.create_interaction(
                {
                    "user_id": user_id,
                    "feature": "goal_breakdown",
                    "prompt_text": goal_title,
                    "response_text": str(result.data.get("summary") or ""),
                    "structured_output": result.data,
                    "requires_approval": True,
                    "approval_status": "pending",
                    "model_name": result.model,
                    "tokens_used": result.tokens_used,
                }
            )
            subgoals = []
            for idx, sg in enumerate((result.data.get("subgoals") or [])[:8], start=1):
                subgoals.append(
                    SubgoalBreakdownSuggestion(
                        position=idx,
                        title=str(sg.get("title") or f"Pillar {idx}")[:160],
                        description=str(sg.get("description") or "")[:500],
                        actions=[str(a)[:160] for a in (sg.get("actions") or [])[:8]],
                    )
                )
            return GoalBreakdownResponse(
                summary=str(result.data.get("summary") or ""),
                subgoals=subgoals,
                ai_interaction_id=interaction["id"],
            )
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to break down goal: {exc.message}") from exc

    async def log_accountability_check_in(
        self,
        user_id: str,
        payload: AccountabilityCheckInRequest,
    ) -> AccountabilityLogResponse:
        try:
            task_title = "a task"
            task_goal_id = None
            if payload.task_id:
                task = await self._task_repo.get_by_id(str(payload.task_id), user_id)
                if not task:
                    raise HTTPException(status_code=404, detail="Task not found.")
                task_title = task["title"]
                task_goal_id = task.get("goal_id")

            recent_logs = await self._ai_repo.list_accountability_logs(user_id)
            recent_reasons = [l.get("reason_code") for l in recent_logs[:10]]

            result = await self._openai.complete_json(
                ACCOUNTABILITY_SYSTEM_PROMPT,
                {
                    "task_title": task_title,
                    "reason_code": payload.reason_code,
                    "reason_details": payload.reason_details,
                    "recent_reasons": recent_reasons,
                },
            )
            recommendation = (
                f"{result.data.get('encouragement', '')} "
                f"{result.data.get('pattern_insight') or ''} "
                f"{result.data.get('recommendation', '')}"
            ).strip()

            log_row = await self._ai_repo.create_accountability_log(
                {
                    "user_id": user_id,
                    "task_id": str(payload.task_id) if payload.task_id else None,
                    "task_occurrence_id": str(payload.task_occurrence_id)
                    if payload.task_occurrence_id
                    else None,
                    "reason_code": payload.reason_code,
                    "reason_details": payload.reason_details,
                    "ai_recommendation": recommendation,
                }
            )
            recovery_row = await self._ai_repo.create_recovery_plan(
                {
                    "user_id": user_id,
                    "accountability_log_id": log_row["id"],
                    "goal_id": task_goal_id,
                    "task_id": str(payload.task_id) if payload.task_id else None,
                    "title": str(result.data.get("recovery_plan_title") or "Gentle recovery plan")[:180],
                    "proposed_changes": result.data.get("proposed_changes") or {},
                    "status": "proposed",
                }
            )
            return AccountabilityLogResponse(
                **log_row,
                recovery_plan=RecoveryPlanResponse(**recovery_row),
            )
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Failed to log accountability check-in: {exc.message}",
            ) from exc

    async def list_accountability_history(self, user_id: str) -> List[AccountabilityLogResponse]:
        try:
            logs = await self._ai_repo.list_accountability_logs(user_id)
            plans = await self._ai_repo.list_recovery_plans(user_id)
            plan_by_log = {
                str(p["accountability_log_id"]): p
                for p in plans
                if p.get("accountability_log_id")
            }
            return [
                AccountabilityLogResponse(
                    **log,
                    recovery_plan=RecoveryPlanResponse(**plan_by_log[str(log["id"])])
                    if str(log["id"]) in plan_by_log
                    else None,
                )
                for log in logs
            ]
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Failed to load accountability history: {exc.message}",
            ) from exc

    async def decide_recovery_plan(
        self,
        user_id: str,
        recovery_id: str,
        payload: RecoveryDecisionRequest,
    ) -> RecoveryPlanResponse:
        try:
            existing = await self._ai_repo.get_recovery_plan(recovery_id, user_id)
            if not existing:
                raise HTTPException(status_code=404, detail="Recovery plan not found.")
            approved_at = (
                datetime.now(timezone.utc).isoformat()
                if payload.decision == "approved"
                else None
            )
            updated = await self._ai_repo.update_recovery_plan(
                recovery_id,
                user_id,
                {"status": payload.decision, "approved_at": approved_at},
            )
            return RecoveryPlanResponse(**updated)
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Failed to update recovery plan: {exc.message}") from exc

    async def ask_assistant(
        self,
        user_id: str,
        payload: AssistantQueryRequest,
    ) -> AssistantQueryResponse:
        try:
            tasks = await self._task_repo.list_all_for_user(user_id)
            goals = await self._goal_repo.list_for_user(user_id)
            logs = await self._ai_repo.list_accountability_logs(user_id)

            context = {
                "user_message": payload.message,
                "active_tasks_count": sum(1 for t in tasks if t.get("status") not in ("completed", "cancelled")),
                "completed_tasks_count": sum(1 for t in tasks if t.get("status") == "completed"),
                "sample_pending_tasks": [
                    {"title": t["title"], "priority": t.get("priority"), "due_at": t.get("due_at")}
                    for t in tasks
                    if t.get("status") not in ("completed", "cancelled")
                ][:15],
                "goals": [
                    {"title": g["title"], "status": g.get("status"), "progress_pct": g.get("progress_pct")}
                    for g in goals
                ][:10],
                "recent_missed_reasons": [l.get("reason_code") for l in logs[:5]],
            }
            result = await self._openai.complete_json(ASSISTANT_SYSTEM_PROMPT, context)
            reply = str(result.data.get("reply") or "")
            steps = [str(s) for s in (result.data.get("suggested_next_steps") or [])[:6]]

            interaction = await self._ai_repo.create_interaction(
                {
                    "user_id": user_id,
                    "feature": "assistant",
                    "prompt_text": payload.message,
                    "response_text": reply,
                    "structured_output": result.data,
                    "requires_approval": False,
                    "approval_status": "not_required",
                    "model_name": result.model,
                    "tokens_used": result.tokens_used,
                }
            )
            return AssistantQueryResponse(
                reply=reply,
                suggested_next_steps=steps,
                ai_interaction_id=interaction["id"],
            )
        except SupabaseRequestError as exc:
            raise HTTPException(status_code=502, detail=f"Assistant error: {exc.message}") from exc

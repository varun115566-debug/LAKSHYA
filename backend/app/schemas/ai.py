"""Pydantic schemas for Phase 5 AI features & approval workflows."""

from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

PlanStatus = Literal["draft", "approved", "archived"]
MissedReasonCode = Literal[
    "too_busy",
    "forgot",
    "too_difficult",
    "not_enough_time",
    "lost_motivation",
    "unexpected_situation",
    "other",
]
RecoveryStatus = Literal["proposed", "approved", "rejected", "completed"]


class AIStatusResponse(BaseModel):
    openai_configured: bool
    model: str


# --- Daily Planner ---
class GenerateDailyPlanRequest(BaseModel):
    plan_date: Optional[date] = None
    available_minutes: int = Field(default=240, ge=30, le=960)


class DailyPlanItemInput(BaseModel):
    task_id: Optional[UUID] = None
    title: str = Field(..., min_length=1, max_length=200)
    duration_minutes: Optional[int] = Field(default=30, ge=5, le=480)
    priority: Literal["high", "medium", "low"] = "medium"
    included: bool = True
    notes: str = Field(default="", max_length=500)


class DailyPlanItemResponse(BaseModel):
    id: UUID
    daily_plan_id: UUID
    task_id: Optional[UUID] = None
    title: str
    duration_minutes: Optional[int] = None
    sort_order: int = 0
    priority: Literal["high", "medium", "low"] = "medium"
    included: bool = True
    completed: bool = False
    notes: str = ""


class DailyPlanResponse(BaseModel):
    id: UUID
    user_id: UUID
    plan_date: date
    status: PlanStatus
    available_minutes: Optional[int] = None
    ai_summary: str = ""
    ai_interaction_id: Optional[UUID] = None
    approved_at: Optional[datetime] = None
    items: List[DailyPlanItemResponse] = []


class SaveDailyPlanDraftRequest(BaseModel):
    items: List[DailyPlanItemInput]


# --- Natural Language Task Parsing ---
class ParseTaskRequest(BaseModel):
    text: str = Field(..., min_length=2, max_length=500)


class ParsedTaskSuggestion(BaseModel):
    title: str
    description: str = ""
    priority: Literal["high", "medium", "low"] = "medium"
    due_at: Optional[datetime] = None
    estimated_minutes: Optional[int] = None
    suggested_category: Optional[str] = None
    category_id: Optional[UUID] = None


# --- Goal Breakdown ---
class GoalBreakdownRequest(BaseModel):
    goal_id: Optional[UUID] = None
    goal_title: Optional[str] = Field(default=None, max_length=160)


class SubgoalBreakdownSuggestion(BaseModel):
    position: int
    title: str
    description: str = ""
    actions: List[str] = []


class GoalBreakdownResponse(BaseModel):
    summary: str = ""
    subgoals: List[SubgoalBreakdownSuggestion] = []
    ai_interaction_id: Optional[UUID] = None


# --- Accountability & Recovery Plans ---
class AccountabilityCheckInRequest(BaseModel):
    task_id: Optional[UUID] = None
    task_occurrence_id: Optional[UUID] = None
    reason_code: MissedReasonCode
    reason_details: str = Field(default="", max_length=1000)


class RecoveryPlanResponse(BaseModel):
    id: UUID
    accountability_log_id: Optional[UUID] = None
    goal_id: Optional[UUID] = None
    task_id: Optional[UUID] = None
    title: str
    proposed_changes: Dict[str, Any] = {}
    status: RecoveryStatus
    approved_at: Optional[datetime] = None
    created_at: Optional[datetime] = None


class AccountabilityLogResponse(BaseModel):
    id: UUID
    task_id: Optional[UUID] = None
    reason_code: MissedReasonCode
    reason_details: str = ""
    ai_recommendation: str = ""
    logged_at: Optional[datetime] = None
    recovery_plan: Optional[RecoveryPlanResponse] = None


class RecoveryDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]


# --- Personal AI Assistant ---
class AssistantQueryRequest(BaseModel):
    message: str = Field(..., min_length=2, max_length=1500)


class AssistantQueryResponse(BaseModel):
    reply: str
    suggested_next_steps: List[str] = []
    ai_interaction_id: Optional[UUID] = None

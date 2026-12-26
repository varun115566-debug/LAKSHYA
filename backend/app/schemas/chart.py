"""Pydantic schemas for the 9×9 Mandala Life Chart system (Phase 3)."""

from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

ChartType = Literal["master", "individual"]
SubgoalStatus = Literal["active", "paused", "completed"]
ActionType = Literal["one_time", "recurring"]


class GoalActionResponse(BaseModel):
    id: UUID
    user_id: UUID
    subgoal_id: UUID
    position: int
    title: str
    description: str = ""
    action_type: ActionType = "one_time"
    is_completed: bool = False
    completed_at: Optional[datetime] = None
    progress_pct: float = 0.0
    linked_task_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class GoalSubgoalResponse(BaseModel):
    id: UUID
    user_id: UUID
    chart_id: UUID
    category_id: Optional[UUID] = None
    position: int
    title: str
    description: str = ""
    progress_pct: float = 0.0
    status: SubgoalStatus = "active"
    actions: List[GoalActionResponse] = []
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class GoalChartResponse(BaseModel):
    id: UUID
    user_id: UUID
    goal_id: Optional[UUID] = None
    chart_type: ChartType
    title: str
    center_label: str = ""
    description: str = ""
    progress_pct: float = 0.0
    unique_entries_count: int = 0
    subgoals: List[GoalSubgoalResponse] = []
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class ChartCenterUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    center_label: Optional[str] = Field(default=None, max_length=160)
    description: Optional[str] = Field(default=None, max_length=2000)


class SubgoalUpsertRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    description: str = Field(default="", max_length=1000)
    category_id: Optional[UUID] = None
    status: SubgoalStatus = "active"

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Supporting goal title cannot be empty.")
        return cleaned


class ActionUpsertRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    description: str = Field(default="", max_length=1000)
    action_type: ActionType = "one_time"
    is_completed: bool = False

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Action title cannot be empty.")
        return cleaned


class CreateTaskFromActionRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    priority: Literal["high", "medium", "low"] = "medium"
    due_at: Optional[datetime] = None
    estimated_minutes: Optional[int] = Field(default=None, ge=0, le=1440)

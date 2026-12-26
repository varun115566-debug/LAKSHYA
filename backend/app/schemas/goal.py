"""Pydantic schemas for Goal Management (Phase 3)."""

from datetime import date, datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

GoalPriority = Literal["high", "medium", "low"]
GoalStatus = Literal["active", "paused", "completed", "archived"]


class GoalCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=160)
    description: str = Field(default="", max_length=2000)
    category_id: Optional[UUID] = None
    priority: GoalPriority = "medium"
    status: GoalStatus = "active"
    start_date: Optional[date] = None
    target_date: Optional[date] = None
    notes: str = Field(default="", max_length=4000)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Goal title cannot be empty.")
        return cleaned

    @model_validator(mode="after")
    def validate_date_range(self):
        if self.start_date and self.target_date and self.target_date < self.start_date:
            raise ValueError("Target date must be on or after the start date.")
        return self


class GoalUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=160)
    description: Optional[str] = Field(default=None, max_length=2000)
    category_id: Optional[UUID] = None
    priority: Optional[GoalPriority] = None
    status: Optional[GoalStatus] = None
    start_date: Optional[date] = None
    target_date: Optional[date] = None
    notes: Optional[str] = Field(default=None, max_length=4000)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Goal title cannot be empty.")
        return cleaned


class GoalResponse(BaseModel):
    id: UUID
    user_id: UUID
    category_id: Optional[UUID] = None
    title: str
    description: str = ""
    priority: GoalPriority = "medium"
    status: GoalStatus = "active"
    start_date: Optional[date] = None
    target_date: Optional[date] = None
    progress_pct: float = 0.0
    notes: str = ""
    completed_at: Optional[datetime] = None
    chart_id: Optional[UUID] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class GoalListResponse(BaseModel):
    goals: List[GoalResponse]
    overall_progress_pct: float = 0.0
    active_count: int = 0
    completed_count: int = 0
    paused_count: int = 0

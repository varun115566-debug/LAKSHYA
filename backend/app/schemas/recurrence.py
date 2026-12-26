"""Pydantic schemas for recurring actions, recurrence rules, and occurrences (Phase 4)."""

from datetime import date, datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

RecurrenceFrequency = Literal["daily", "weekly"]
RecurrenceStatus = Literal["active", "paused", "stopped"]
OccurrenceStatus = Literal[
    "pending", "in_progress", "completed", "missed", "skipped", "postponed", "cancelled"
]


class RecurrenceCreateRequest(BaseModel):
    task_id: UUID
    frequency: RecurrenceFrequency
    interval_value: int = Field(default=1, ge=1, le=52)
    days_of_week: List[int] = Field(default_factory=list)  # 0=Sun..6=Sat for weekly
    start_date: date
    end_date: Optional[date] = None

    @field_validator("days_of_week")
    @classmethod
    def validate_days(cls, values: List[int]) -> List[int]:
        unique = sorted(set(values))
        for d in unique:
            if d < 0 or d > 6:
                raise ValueError("days_of_week entries must be between 0 (Sun) and 6 (Sat).")
        return unique

    @model_validator(mode="after")
    def validate_dates(self):
        if self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date.")
        return self


class RecurrenceUpdateRequest(BaseModel):
    frequency: Optional[RecurrenceFrequency] = None
    interval_value: Optional[int] = Field(default=None, ge=1, le=52)
    days_of_week: Optional[List[int]] = None
    end_date: Optional[date] = None
    status: Optional[RecurrenceStatus] = None

    @field_validator("days_of_week")
    @classmethod
    def validate_days(cls, values: Optional[List[int]]) -> Optional[List[int]]:
        if values is None:
            return None
        unique = sorted(set(values))
        for d in unique:
            if d < 0 or d > 6:
                raise ValueError("days_of_week entries must be between 0 (Sun) and 6 (Sat).")
        return unique


class RecurrenceRuleResponse(BaseModel):
    id: UUID
    user_id: UUID
    frequency: RecurrenceFrequency
    interval_value: int = 1
    days_of_week: List[int] = []
    start_date: date
    end_date: Optional[date] = None
    status: RecurrenceStatus = "active"
    paused_at: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class TaskOccurrenceResponse(BaseModel):
    id: UUID
    user_id: UUID
    task_id: UUID
    goal_action_id: Optional[UUID] = None
    scheduled_date: date
    scheduled_at: Optional[datetime] = None
    status: OccurrenceStatus = "pending"
    completed_at: Optional[datetime] = None
    notes: str = ""
    task_title: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class OccurrenceUpdateRequest(BaseModel):
    status: Optional[OccurrenceStatus] = None
    scheduled_date: Optional[date] = None
    notes: Optional[str] = Field(default=None, max_length=1000)


class RecurringTaskSummary(BaseModel):
    task_id: UUID
    task_title: str
    goal_id: Optional[UUID] = None
    goal_action_id: Optional[UUID] = None
    category_id: Optional[UUID] = None
    rule: RecurrenceRuleResponse
    completed_count: int = 0
    missed_count: int = 0
    pending_count: int = 0
    consistency_pct: float = 0.0
    occurrences: List[TaskOccurrenceResponse] = []

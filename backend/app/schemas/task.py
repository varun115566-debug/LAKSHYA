"""Pydantic schemas for task management (Phase 2)."""

from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

TaskPriority = Literal["high", "medium", "low"]
TaskStatus = Literal["pending", "in_progress", "completed", "postponed", "cancelled"]
TaskView = Literal["today", "upcoming", "overdue", "completed", "all"]
TaskSource = Literal["manual", "ai_nl", "voice", "note", "goal_action"]


class TaskCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    category_id: Optional[UUID] = None
    priority: TaskPriority = "medium"
    status: TaskStatus = "pending"
    due_at: Optional[datetime] = None
    estimated_minutes: Optional[int] = Field(default=None, ge=0, le=1440)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Task title cannot be empty.")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str) -> str:
        return value.strip()


class TaskUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    category_id: Optional[UUID] = None
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    due_at: Optional[datetime] = None
    estimated_minutes: Optional[int] = Field(default=None, ge=0, le=1440)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Task title cannot be empty.")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: Optional[str]) -> Optional[str]:
        return value.strip() if value is not None else None


class TaskResponse(BaseModel):
    id: UUID
    user_id: UUID
    category_id: Optional[UUID] = None
    goal_id: Optional[UUID] = None
    goal_action_id: Optional[UUID] = None
    recurrence_rule_id: Optional[UUID] = None
    title: str
    description: str = ""
    priority: TaskPriority = "medium"
    status: TaskStatus = "pending"
    due_at: Optional[datetime] = None
    estimated_minutes: Optional[int] = None
    is_recurring: bool = False
    completed_at: Optional[datetime] = None
    source: TaskSource = "manual"
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class TaskCountsResponse(BaseModel):
    today: int = 0
    upcoming: int = 0
    overdue: int = 0
    completed: int = 0
    all: int = 0
    pending: int = 0
    in_progress: int = 0
    completion_pct: float = 0.0


class TaskListResponse(BaseModel):
    tasks: List[TaskResponse]
    counts: TaskCountsResponse
    timezone: str = "UTC"

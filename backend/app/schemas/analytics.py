"""Pydantic schemas for Analytics & Reports (Phase 4)."""

from datetime import date
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class DailyCompletionPoint(BaseModel):
    date: date
    completed: int = 0
    total_due: int = 0
    completion_pct: float = 0.0


class GoalProgressSummaryItem(BaseModel):
    id: UUID
    title: str
    status: str
    progress_pct: float = 0.0
    subgoals_count: int = 0


class ProgressHistoryPoint(BaseModel):
    recorded_date: date
    progress_pct: float
    completed_occurrences: int = 0
    total_occurrences: int = 0
    goal_id: Optional[UUID] = None


class HabitConsistencyItem(BaseModel):
    task_id: UUID
    title: str
    frequency: str
    completed: int = 0
    missed: int = 0
    eligible_total: int = 0
    consistency_pct: float = 0.0


class AnalyticsSummaryResponse(BaseModel):
    timezone: str = "UTC"
    today_completed: int = 0
    today_total: int = 0
    today_pct: float = 0.0
    week_completed: int = 0
    week_total: int = 0
    week_pct: float = 0.0
    month_completed: int = 0
    month_total: int = 0
    month_pct: float = 0.0
    recurring_consistency_pct: float = 0.0
    overall_goal_progress_pct: float = 0.0
    daily_trend: List[DailyCompletionPoint] = []
    goal_progress: List[GoalProgressSummaryItem] = []
    habits: List[HabitConsistencyItem] = []
    progress_history: List[ProgressHistoryPoint] = []

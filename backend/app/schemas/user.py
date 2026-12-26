"""Pydantic schemas for user profile, preferences, and dashboard summary."""

from datetime import datetime
from typing import Literal, Optional
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, Field, field_validator


class ProfileResponse(BaseModel):
    id: UUID
    email: Optional[str] = None
    full_name: str = ""
    avatar_url: Optional[str] = None
    timezone: str = "UTC"
    bio: str = ""
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, max_length=120)
    avatar_url: Optional[str] = Field(default=None, max_length=500)
    timezone: Optional[str] = Field(default=None, max_length=64)
    bio: Optional[str] = Field(default=None, max_length=500)

    @field_validator("full_name")
    @classmethod
    def strip_full_name(cls, value: Optional[str]) -> Optional[str]:
        return value.strip() if value is not None else None

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        try:
            ZoneInfo(cleaned)
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError(f"Invalid IANA timezone: {cleaned}") from exc
        return cleaned


class PreferencesResponse(BaseModel):
    id: UUID
    user_id: UUID
    theme: Literal["light", "dark", "system"] = "light"
    week_starts_on: int = 1
    daily_plan_reminder_time: str = "08:00:00"
    weekly_review_day: int = 0
    weekly_review_time: str = "18:00:00"
    email_notifications: bool = True
    push_notifications: bool = True
    in_app_notifications: bool = True
    ai_suggestions_enabled: bool = True
    onboarding_completed: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class PreferencesUpdateRequest(BaseModel):
    theme: Optional[Literal["light", "dark", "system"]] = None
    week_starts_on: Optional[int] = Field(default=None, ge=0, le=6)
    daily_plan_reminder_time: Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}(:\d{2})?$")
    weekly_review_day: Optional[int] = Field(default=None, ge=0, le=6)
    weekly_review_time: Optional[str] = Field(default=None, pattern=r"^\d{2}:\d{2}(:\d{2})?$")
    email_notifications: Optional[bool] = None
    push_notifications: Optional[bool] = None
    in_app_notifications: Optional[bool] = None
    ai_suggestions_enabled: Optional[bool] = None
    onboarding_completed: Optional[bool] = None


class WorkspaceCounts(BaseModel):
    categories: int = 0
    goals: int = 0
    tasks: int = 0


class MeResponse(BaseModel):
    profile: ProfileResponse
    preferences: PreferencesResponse
    counts: WorkspaceCounts

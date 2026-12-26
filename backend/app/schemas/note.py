"""Pydantic schemas for Notes & Ideas (Phase 4)."""

from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

NoteType = Literal["note", "idea"]


class NoteCreateRequest(BaseModel):
    note_type: NoteType = "note"
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(default="", max_length=10000)
    category_id: Optional[UUID] = None
    goal_id: Optional[UUID] = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Title cannot be empty.")
        return cleaned


class NoteUpdateRequest(BaseModel):
    note_type: Optional[NoteType] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    content: Optional[str] = Field(default=None, max_length=10000)
    category_id: Optional[UUID] = None
    goal_id: Optional[UUID] = None
    is_archived: Optional[bool] = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Title cannot be empty.")
        return cleaned


class NoteResponse(BaseModel):
    id: UUID
    user_id: UUID
    category_id: Optional[UUID] = None
    goal_id: Optional[UUID] = None
    note_type: NoteType = "note"
    title: str
    content: str = ""
    is_archived: bool = False
    converted_task_id: Optional[UUID] = None
    converted_goal_id: Optional[UUID] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class NoteListResponse(BaseModel):
    notes: List[NoteResponse]
    notes_count: int = 0
    ideas_count: int = 0

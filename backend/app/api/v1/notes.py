"""Notes & Ideas API routes (Phase 4)."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.database import SupabaseRestClient
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.repositories.category_repository import CategoryRepository
from app.repositories.chart_repository import ChartRepository
from app.repositories.goal_repository import GoalRepository
from app.repositories.note_repository import NoteRepository
from app.repositories.task_repository import TaskRepository
from app.schemas.goal import GoalResponse
from app.schemas.note import (
    NoteCreateRequest,
    NoteListResponse,
    NoteResponse,
    NoteType,
    NoteUpdateRequest,
)
from app.schemas.task import TaskResponse
from app.services.note_service import NoteService

router = APIRouter(prefix="/notes", tags=["Notes & Ideas"])


def get_note_service(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> NoteService:
    db = SupabaseRestClient(access_token=current_user.access_token)
    return NoteService(
        repo=NoteRepository(db),
        category_repo=CategoryRepository(db),
        task_repo=TaskRepository(db),
        goal_repo=GoalRepository(db),
        chart_repo=ChartRepository(db),
    )


@router.get("", response_model=NoteListResponse)
async def list_notes(
    note_type: Optional[NoteType] = Query(default=None, alias="type"),
    category_id: Optional[UUID] = Query(default=None),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: NoteService = Depends(get_note_service),
):
    return await service.list_notes(
        current_user.id,
        note_type=note_type,
        category_id=str(category_id) if category_id else None,
    )


@router.post("", response_model=NoteResponse, status_code=status.HTTP_201_CREATED)
async def create_note(
    payload: NoteCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: NoteService = Depends(get_note_service),
):
    return await service.create_note(current_user.id, payload)


@router.patch("/{note_id}", response_model=NoteResponse)
async def update_note(
    note_id: UUID,
    payload: NoteUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: NoteService = Depends(get_note_service),
):
    return await service.update_note(current_user.id, str(note_id), payload)


@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note(
    note_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: NoteService = Depends(get_note_service),
):
    await service.delete_note(current_user.id, str(note_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{note_id}/convert-to-task", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def convert_note_to_task(
    note_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: NoteService = Depends(get_note_service),
):
    return await service.convert_to_task(current_user.id, str(note_id))


@router.post("/{note_id}/convert-to-goal", response_model=GoalResponse, status_code=status.HTTP_201_CREATED)
async def convert_idea_to_goal(
    note_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: NoteService = Depends(get_note_service),
):
    return await service.convert_to_goal(current_user.id, str(note_id))

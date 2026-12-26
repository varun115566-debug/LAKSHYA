"""Task management API routes (Phase 2)."""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.database import SupabaseRestClient
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.repositories.category_repository import CategoryRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.schemas.task import (
    TaskCreateRequest,
    TaskListResponse,
    TaskPriority,
    TaskResponse,
    TaskUpdateRequest,
    TaskView,
)
from app.services.task_service import TaskService

router = APIRouter(prefix="/tasks", tags=["Tasks"])


def get_task_service(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> TaskService:
    db = SupabaseRestClient(access_token=current_user.access_token)
    return TaskService(
        repo=TaskRepository(db),
        user_repo=UserRepository(db),
        category_repo=CategoryRepository(db),
    )


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    view: TaskView = Query(default="all"),
    category_id: Optional[UUID] = Query(default=None),
    priority: Optional[TaskPriority] = Query(default=None),
    search: Optional[str] = Query(default=None, max_length=120),
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: TaskService = Depends(get_task_service),
):
    return await service.list_tasks(
        user_id=current_user.id,
        view=view,
        category_id=str(category_id) if category_id else None,
        priority=priority,
        search=search,
    )


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: TaskService = Depends(get_task_service),
):
    return await service.get_task(current_user.id, str(task_id))


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: TaskService = Depends(get_task_service),
):
    return await service.create_task(current_user.id, payload)


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: UUID,
    payload: TaskUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: TaskService = Depends(get_task_service),
):
    return await service.update_task(current_user.id, str(task_id), payload)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: TaskService = Depends(get_task_service),
):
    await service.delete_task(current_user.id, str(task_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)

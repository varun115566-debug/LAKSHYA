"""Categories API routes (default system categories + user custom categories)."""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status

from app.core.database import SupabaseRestClient
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.repositories.category_repository import CategoryRepository
from app.schemas.category import CategoryCreateRequest, CategoryResponse
from app.services.category_service import CategoryService

router = APIRouter(prefix="/categories", tags=["Categories"])


def get_category_service(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> CategoryService:
    db = SupabaseRestClient(access_token=current_user.access_token)
    return CategoryService(CategoryRepository(db))


@router.get("", response_model=List[CategoryResponse])
async def list_categories(
    service: CategoryService = Depends(get_category_service),
):
    return await service.list_categories()


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    payload: CategoryCreateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CategoryService = Depends(get_category_service),
):
    return await service.create_category(current_user.id, payload)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: UUID,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: CategoryService = Depends(get_category_service),
):
    await service.delete_category(current_user.id, str(category_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)

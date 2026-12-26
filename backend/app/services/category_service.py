"""Service layer for category listing, creation, and safe deletion."""

from typing import List

from fastapi import HTTPException, status

from app.core.database import SupabaseRequestError
from app.repositories.category_repository import CategoryRepository
from app.schemas.category import CategoryCreateRequest, CategoryResponse
from app.utils.slugify import slugify


class CategoryService:
    def __init__(self, repo: CategoryRepository):
        self._repo = repo

    async def list_categories(self) -> List[CategoryResponse]:
        try:
            rows = await self._repo.list_visible()
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to load categories: {exc.message}",
            ) from exc
        return [CategoryResponse(**row) for row in rows]

    async def create_category(
        self,
        user_id: str,
        payload: CategoryCreateRequest,
    ) -> CategoryResponse:
        slug = slugify(payload.name)
        try:
            row = await self._repo.create(
                {
                    "user_id": user_id,
                    "name": payload.name,
                    "slug": slug,
                    "color": payload.color.upper(),
                    "icon": payload.icon.strip(),
                    "is_default": False,
                    "sort_order": 100,
                }
            )
        except SupabaseRequestError as exc:
            if exc.status_code == 409:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A category with this name already exists.",
                ) from exc
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to create category: {exc.message}",
            ) from exc
        return CategoryResponse(**row)

    async def delete_category(self, user_id: str, category_id: str) -> None:
        try:
            existing = await self._repo.get_by_id(category_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to verify category: {exc.message}",
            ) from exc

        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found.",
            )
        if existing.get("is_default"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Default categories cannot be deleted.",
            )
        if str(existing.get("user_id")) != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only delete your own categories.",
            )

        try:
            deleted = await self._repo.delete_own(category_id, user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to delete category: {exc.message}",
            ) from exc

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found.",
            )

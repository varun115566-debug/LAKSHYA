"""Service layer for user profile, preferences, and Phase 1 dashboard data."""

from typing import Any, Dict, Optional

from fastapi import HTTPException, status

from app.core.database import SupabaseRequestError
from app.repositories.user_repository import UserRepository
from app.schemas.user import (
    MeResponse,
    PreferencesResponse,
    PreferencesUpdateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    WorkspaceCounts,
)


class UserService:
    def __init__(self, repo: UserRepository):
        self._repo = repo

    async def get_me(self, user_id: str, email: Optional[str]) -> MeResponse:
        try:
            profile_row = await self._repo.ensure_profile(user_id, email)
            prefs_row = await self._repo.ensure_preferences(user_id)
            counts_row = await self._repo.get_workspace_counts(user_id)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to load user workspace: {exc.message}",
            ) from exc

        return MeResponse(
            profile=ProfileResponse(**profile_row),
            preferences=PreferencesResponse(**prefs_row),
            counts=WorkspaceCounts(**counts_row),
        )

    async def update_profile(
        self,
        user_id: str,
        payload: ProfileUpdateRequest,
    ) -> ProfileResponse:
        updates: Dict[str, Any] = payload.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide at least one profile field to update.",
            )

        try:
            await self._repo.ensure_profile(user_id, None)
            updated = await self._repo.update_profile(user_id, updates)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to update profile: {exc.message}",
            ) from exc

        if not updated:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
        return ProfileResponse(**updated)

    async def update_preferences(
        self,
        user_id: str,
        payload: PreferencesUpdateRequest,
    ) -> PreferencesResponse:
        updates: Dict[str, Any] = payload.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide at least one preference field to update.",
            )

        try:
            await self._repo.ensure_preferences(user_id)
            updated = await self._repo.update_preferences(user_id, updates)
        except SupabaseRequestError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to update preferences: {exc.message}",
            ) from exc

        if not updated:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Preferences record not found.",
            )
        return PreferencesResponse(**updated)

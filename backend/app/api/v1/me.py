"""Authenticated user profile, preferences, and workspace summary routes."""

from fastapi import APIRouter, Depends

from app.core.database import SupabaseRestClient
from app.middleware.auth import AuthenticatedUser, get_current_user
from app.repositories.user_repository import UserRepository
from app.schemas.user import (
    MeResponse,
    PreferencesResponse,
    PreferencesUpdateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
)
from app.services.user_service import UserService

router = APIRouter(prefix="/me", tags=["Users"])


def get_user_service(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> UserService:
    db = SupabaseRestClient(access_token=current_user.access_token)
    return UserService(UserRepository(db))


@router.get("", response_model=MeResponse)
async def read_me(
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    return await service.get_me(current_user.id, current_user.email)


@router.patch("/profile", response_model=ProfileResponse)
async def update_profile(
    payload: ProfileUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    return await service.update_profile(current_user.id, payload)


@router.patch("/preferences", response_model=PreferencesResponse)
async def update_preferences(
    payload: PreferencesUpdateRequest,
    current_user: AuthenticatedUser = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    return await service.update_preferences(current_user.id, payload)

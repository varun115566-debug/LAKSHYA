"""Root router for API v1 endpoints."""

from fastapi import APIRouter

from app.api.v1 import ai, analytics, calendar, categories, charts, goals, health, me, notes, push, recurrence, tasks

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(me.router)
api_router.include_router(categories.router)
api_router.include_router(tasks.router)
api_router.include_router(goals.router)
api_router.include_router(charts.router)
api_router.include_router(recurrence.router)
api_router.include_router(notes.router)
api_router.include_router(analytics.router)
api_router.include_router(ai.router)
api_router.include_router(calendar.router)
api_router.include_router(push.router)

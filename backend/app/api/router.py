from fastapi import APIRouter

from backend.app.api.routes import health, sessions, workouts

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(sessions.router, prefix="/sessions", tags=["sessions"])
api_router.include_router(workouts.router, prefix="/workouts", tags=["workouts"])

from fastapi import APIRouter

from backend.app.api.routes import health, workouts

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(workouts.router, prefix="/workouts", tags=["workouts"])

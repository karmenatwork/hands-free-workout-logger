from fastapi import APIRouter

from backend.app.schemas.health import HealthCheck

router = APIRouter()


@router.get("/health", response_model=HealthCheck)
def health_check() -> HealthCheck:
    return HealthCheck(status="ok")

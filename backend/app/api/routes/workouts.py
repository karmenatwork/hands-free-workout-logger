from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.schemas.workout import (
    ParseWorkoutRequest,
    ParsedWorkoutEvent,
    WorkoutCreate,
    WorkoutRead,
)
from backend.app.services.workout_parser import parse_workout_text
from backend.app.services.workout_service import create_workout, list_workouts

router = APIRouter()


@router.get("/", response_model=list[WorkoutRead])
def get_workouts(db: Session = Depends(get_db)) -> list[WorkoutRead]:
    return list_workouts(db)


@router.post("/", response_model=WorkoutRead, status_code=status.HTTP_201_CREATED)
def create_workout_entry(
    payload: WorkoutCreate, db: Session = Depends(get_db)
) -> WorkoutRead:
    return create_workout(db, payload)


@router.post("/parse", response_model=ParsedWorkoutEvent)
def parse_workout(payload: ParseWorkoutRequest) -> ParsedWorkoutEvent:
    return parse_workout_text(payload.text)

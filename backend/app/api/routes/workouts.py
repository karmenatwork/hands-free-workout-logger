from fastapi import APIRouter, Depends, HTTPException, status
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
    try:
        parsed = parse_workout_text(payload.text)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to parse workout text.",
        ) from exc

    if parsed.event_type == "unknown":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                "Unsupported workout text format. Try phrases like "
                "'Squat, 100 pounds for 10', 'I got 8', or "
                "'Yesterday I did dumbbell lateral raise for 3 sets of 8, 15 pounds', "
                "or '2 Squats, 10 reps each'."
            ),
        )

    return parsed

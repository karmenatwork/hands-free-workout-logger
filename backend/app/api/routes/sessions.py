from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.schemas.workout import ParseWorkoutRequest, WorkoutSetRead
from backend.app.services.session_event_service import (
    IncompleteSetNotFoundError,
    SessionNotFoundError,
    UnsupportedWorkoutEventError,
    process_session_event,
)

router = APIRouter()


@router.post(
    "/{session_id}/events",
    response_model=WorkoutSetRead,
)
def create_session_event(
    session_id: int, payload: ParseWorkoutRequest, db: Session = Depends(get_db)
) -> WorkoutSetRead:
    try:
        return process_session_event(db, session_id, payload.text)
    except SessionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workout session {session_id} was not found.",
        ) from exc
    except IncompleteSetNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No incomplete set found to update for this session.",
        ) from exc
    except UnsupportedWorkoutEventError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "Unsupported workout text format. Try phrases like "
                "'Squat 100 pounds for 10 reps' or 'Done, got 9'."
            ),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process workout event.",
        ) from exc

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.schemas.workout import ParseWorkoutRequest, SessionEventResult
from backend.app.schemas.workout import WorkoutSessionCreate, WorkoutSessionRead
from backend.app.services.session_event_service import (
    AmbiguousIncompleteSetError,
    IncompleteSetNotFoundError,
    SessionNotFoundError,
    UnsupportedWorkoutEventError,
    export_session_sets_csv,
    process_session_event,
)
from backend.app.services.session_service import create_workout_session, get_workout_session

router = APIRouter()


@router.post("", response_model=WorkoutSessionRead, status_code=status.HTTP_201_CREATED)
def create_session(
    payload: WorkoutSessionCreate | None = None, db: Session = Depends(get_db)
) -> WorkoutSessionRead:
    session_payload = payload or WorkoutSessionCreate()
    return create_workout_session(db, session_payload)


@router.get("/{session_id}", response_model=WorkoutSessionRead)
def get_session(session_id: int, db: Session = Depends(get_db)) -> WorkoutSessionRead:
    workout_session = get_workout_session(db, session_id)
    if workout_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workout session {session_id} was not found.",
        )
    return workout_session


@router.post(
    "/{session_id}/events",
    response_model=SessionEventResult,
)
def add_session_event(
    session_id: int, payload: ParseWorkoutRequest, db: Session = Depends(get_db)
) -> SessionEventResult:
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
    except AmbiguousIncompleteSetError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Multiple incomplete sets found; completion target is ambiguous.",
        ) from exc
    except UnsupportedWorkoutEventError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                "Unsupported workout text format. Try phrases like "
                "'Squat, 100 pounds for 10', 'I got 8', or "
                "'Yesterday I did dumbbell lateral raise for 3 sets of 8, 15 pounds', "
                "or '2 Squats, 10 reps each'."
            ),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process workout event.",
        ) from exc


@router.get("/{session_id}/export.csv")
def export_session_csv(session_id: int, db: Session = Depends(get_db)) -> Response:
    try:
        csv_content = export_session_sets_csv(db, session_id)
    except SessionNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workout session {session_id} was not found.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export workout session.",
        ) from exc

    headers = {
        "Content-Disposition": f'attachment; filename="session-{session_id}-export.csv"'
    }
    return Response(content=csv_content, media_type="text/csv", headers=headers)

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.schemas.workout import ParseWorkoutRequest, WorkoutSetRead
from backend.app.services.session_event_service import (
    IncompleteSetNotFoundError,
    SessionNotFoundError,
    UnsupportedWorkoutEventError,
    export_session_sets_csv,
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
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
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

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.app.models.workout_session import WorkoutSession
from backend.app.models.workout_set import WorkoutSet
from backend.app.schemas.workout import WorkoutSessionCreate


def create_workout_session(db: Session, payload: WorkoutSessionCreate) -> WorkoutSession:
    workout_session = WorkoutSession(**payload.model_dump())
    db.add(workout_session)
    db.commit()
    db.refresh(workout_session)
    return workout_session


def get_workout_session(db: Session, session_id: int) -> WorkoutSession | None:
    statement = (
        select(WorkoutSession)
        .options(selectinload(WorkoutSession.sets))
        .where(WorkoutSession.id == session_id)
    )
    workout_session = db.scalars(statement).first()
    if workout_session is None:
        return None

    workout_session.sets.sort(key=_sort_workout_sets)
    return workout_session


def _sort_workout_sets(workout_set: WorkoutSet) -> tuple:
    return (workout_set.timestamp, workout_set.id)

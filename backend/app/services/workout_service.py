from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models.workout import Workout
from backend.app.schemas.workout import WorkoutCreate


def list_workouts(db: Session) -> list[Workout]:
    return list(db.scalars(select(Workout).order_by(Workout.id.desc())))


def create_workout(db: Session, payload: WorkoutCreate) -> Workout:
    workout = Workout(**payload.model_dump())
    db.add(workout)
    db.commit()
    db.refresh(workout)
    return workout

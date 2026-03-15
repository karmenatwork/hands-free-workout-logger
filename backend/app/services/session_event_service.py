from datetime import date, datetime, time, timedelta
import csv
from io import StringIO

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.models.workout_session import WorkoutSession
from backend.app.models.workout_set import WorkoutSet
from backend.app.services.workout_parser import parse_workout_text


class SessionNotFoundError(Exception):
    pass


class IncompleteSetNotFoundError(Exception):
    pass


class UnsupportedWorkoutEventError(Exception):
    pass


def process_session_event(db: Session, session_id: int, text: str) -> WorkoutSet:
    session = db.get(WorkoutSession, session_id)
    if session is None:
        raise SessionNotFoundError

    parsed = parse_workout_text(text)
    if parsed.event_type == "unknown":
        raise UnsupportedWorkoutEventError

    if parsed.event_type == "planned_set":
        return _create_planned_set(db, session_id, parsed)

    if parsed.event_type == "log_completed_exercise_summary":
        created_sets = _create_completed_summary_sets(db, session_id, parsed)
        return created_sets[-1]

    if parsed.event_type == "set_result":
        return _complete_most_recent_set(db, session_id, parsed.actual_reps)

    raise UnsupportedWorkoutEventError


def export_session_sets_csv(db: Session, session_id: int) -> str:
    session = db.get(WorkoutSession, session_id)
    if session is None:
        raise SessionNotFoundError

    statement = (
        select(WorkoutSet)
        .where(WorkoutSet.session_id == session_id)
        .order_by(WorkoutSet.timestamp.asc(), WorkoutSet.id.asc())
    )
    workout_sets = list(db.scalars(statement))

    output = StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        [
            "date",
            "time",
            "exercise_name",
            "set_number",
            "weight",
            "weight_unit",
            "target_reps",
            "actual_reps",
        ]
    )

    for workout_set in workout_sets:
        writer.writerow(
            [
                workout_set.timestamp.date().isoformat(),
                workout_set.timestamp.time().isoformat(timespec="seconds"),
                workout_set.exercise_name,
                workout_set.set_number,
                workout_set.weight,
                workout_set.weight_unit,
                workout_set.target_reps,
                workout_set.actual_reps,
            ]
        )

    return output.getvalue()


def _create_planned_set(db: Session, session_id: int, parsed_event) -> WorkoutSet:
    exercise_name = parsed_event.exercise_name
    next_set_number = _get_next_set_number(db, session_id, exercise_name)
    workout_set = WorkoutSet(
        session_id=session_id,
        exercise_name=exercise_name,
        set_number=next_set_number,
        weight=parsed_event.weight,
        weight_unit=parsed_event.weight_unit,
        target_reps=parsed_event.target_reps,
        actual_reps=parsed_event.actual_reps,
        created_from_text=True,
    )
    db.add(workout_set)
    db.commit()
    db.refresh(workout_set)
    return workout_set


def _create_completed_summary_sets(
    db: Session, session_id: int, parsed_event
) -> list[WorkoutSet]:
    resolved_date = _resolve_relative_date(parsed_event.relative_date)
    base_timestamp = datetime.combine(resolved_date, time(hour=12, minute=0))
    next_set_number = _get_next_set_number(db, session_id, parsed_event.exercise_name)
    workout_sets: list[WorkoutSet] = []

    for index in range(parsed_event.set_count or 0):
        workout_set = WorkoutSet(
            session_id=session_id,
            timestamp=base_timestamp + timedelta(minutes=index),
            exercise_name=parsed_event.exercise_name,
            set_number=next_set_number + index,
            weight=parsed_event.weight,
            weight_unit=parsed_event.weight_unit,
            target_reps=parsed_event.target_reps,
            actual_reps=parsed_event.actual_reps,
            created_from_text=True,
        )
        db.add(workout_set)
        workout_sets.append(workout_set)

    db.commit()
    for workout_set in workout_sets:
        db.refresh(workout_set)
    return workout_sets


def _complete_most_recent_set(
    db: Session, session_id: int, actual_reps: int | None
) -> WorkoutSet:
    statement = (
        select(WorkoutSet)
        .where(
            WorkoutSet.session_id == session_id,
            WorkoutSet.actual_reps.is_(None),
        )
        .order_by(WorkoutSet.timestamp.desc(), WorkoutSet.id.desc())
    )
    workout_set = db.scalars(statement).first()
    if workout_set is None:
        raise IncompleteSetNotFoundError

    workout_set.actual_reps = actual_reps
    db.commit()
    db.refresh(workout_set)
    return workout_set


def _get_next_set_number(db: Session, session_id: int, exercise_name: str | None) -> int:
    if not exercise_name:
        return 1

    statement = select(func.max(WorkoutSet.set_number)).where(
        WorkoutSet.session_id == session_id,
        WorkoutSet.exercise_name == exercise_name,
    )
    current_max = db.scalar(statement)
    return 1 if current_max is None else int(current_max) + 1


def _resolve_relative_date(relative_date: str | None) -> date:
    if relative_date == "yesterday":
        return date.today() - timedelta(days=1)
    return date.today()

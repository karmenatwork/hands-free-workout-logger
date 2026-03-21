from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
import csv
from io import StringIO

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.models.workout_session import WorkoutSession
from backend.app.models.workout_set import WorkoutSet
from backend.app.schemas.workout import SessionEventResult
from backend.app.services.workout_parser import parse_workout_text


class SessionNotFoundError(Exception):
    pass


class IncompleteSetNotFoundError(Exception):
    pass


class UnsupportedWorkoutEventError(Exception):
    pass

def process_session_event(db: Session, session_id: int, text: str) -> SessionEventResult:
    session = db.get(WorkoutSession, session_id)
    if session is None:
        raise SessionNotFoundError

    parsed = parse_workout_text(text)
    if parsed.intent == "unknown":
        raise UnsupportedWorkoutEventError

    if parsed.intent == "log_set_plan":
        created_set = _create_log_set_plan(db, session, parsed)
        return SessionEventResult(
            parsed_event=parsed,
            created_sets=[created_set],
            updated_set=None,
            message="Created 1 set",
        )

    if parsed.intent == "log_completed_exercise_summary":
        created_sets = _create_completed_summary_sets(db, session, parsed)
        return SessionEventResult(
            parsed_event=parsed,
            created_sets=created_sets,
            updated_set=None,
            message=f"Logged {len(created_sets)} sets",
        )

    if parsed.intent == "complete_set":
        updated_set = _complete_most_recent_set(db, session_id, parsed.actual_reps)
        return SessionEventResult(
            parsed_event=parsed,
            created_sets=[],
            updated_set=updated_set,
            message="Updated last set",
        )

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
            "timezone",
            "local_timestamp",
            "exercise_name",
            "set_number",
            "weight",
            "weight_unit",
            "target_reps",
            "actual_reps",
        ]
    )

    for workout_set in workout_sets:
        localized_timestamp = _localize_timestamp(
            workout_set.timestamp,
            user_timezone=session.user_timezone,
        )
        writer.writerow(
            [
                localized_timestamp.date().isoformat(),
                localized_timestamp.time().isoformat(timespec="seconds"),
                session.user_timezone,
                localized_timestamp.isoformat(timespec="seconds"),
                workout_set.exercise_name,
                workout_set.set_number,
                workout_set.weight,
                workout_set.weight_unit,
                workout_set.target_reps,
                workout_set.actual_reps,
            ]
        )

    return output.getvalue()


def _build_event_base_timestamp(
    *,
    user_timezone: str,
    relative_date: str | None,
    explicit_time: time | None = None,
    now: datetime | None = None,
) -> datetime:
    timezone_info = ZoneInfo(user_timezone)
    local_now = now.astimezone(timezone_info) if now is not None else datetime.now(timezone_info)

    local_event_time = local_now
    if relative_date == "yesterday":
        local_event_time = local_event_time - timedelta(days=1)

    resolved_time = explicit_time or local_event_time.timetz()
    local_event_time = local_event_time.replace(
        hour=resolved_time.hour,
        minute=resolved_time.minute,
        second=resolved_time.second,
        microsecond=resolved_time.microsecond,
    )

    return local_event_time.astimezone(timezone.utc)


def _create_log_set_plan(db: Session, session: WorkoutSession, parsed_event) -> WorkoutSet:
    exercise_name = parsed_event.exercise_name
    next_set_number = _get_next_set_number(db, session.id, exercise_name)
    timestamp = _build_event_base_timestamp(
        user_timezone=session.user_timezone,
        relative_date=None,
    )
    workout_set = WorkoutSet(
        session_id=session.id,
        timestamp=timestamp,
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
    db: Session, session: WorkoutSession, parsed_event
) -> list[WorkoutSet]:
    base_timestamp = _build_event_base_timestamp(
        user_timezone=session.user_timezone,
        relative_date=parsed_event.relative_date,
        explicit_time=None,
    )
    next_set_number = _get_next_set_number(db, session.id, parsed_event.exercise_name)
    workout_sets: list[WorkoutSet] = []

    for index in range(parsed_event.set_count or 0):
        workout_set = WorkoutSet(
            session_id=session.id,
            timestamp=base_timestamp + timedelta(minutes=index),
            exercise_name=parsed_event.exercise_name,
            set_number=next_set_number + index,
            weight=parsed_event.weight,
            weight_unit=parsed_event.weight_unit,
            target_reps=parsed_event.reps_per_set,
            actual_reps=parsed_event.reps_per_set,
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


def _localize_timestamp(timestamp: datetime, *, user_timezone: str) -> datetime:
    utc_timestamp = (
        timestamp.replace(tzinfo=timezone.utc) if timestamp.tzinfo is None else timestamp.astimezone(timezone.utc)
    )
    return utc_timestamp.astimezone(ZoneInfo(user_timezone))

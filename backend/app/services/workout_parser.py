import re

from backend.app.schemas.workout import ParsedWorkoutEvent

PLANNED_SET_WITH_EXERCISE_PATTERN = re.compile(
    r"^\s*(?P<exercise_name>[A-Za-z][A-Za-z\s-]*)\s*,?\s*"
    r"(?P<weight>\d+(?:\.\d+)?)\s+"
    r"(?:(?P<weight_unit>pounds?|lbs?|kilograms?|kgs?)\s+)?for\s+"
    r"(?P<target_reps>\d+)(?:\s+reps?)?\s*$",
    re.IGNORECASE,
)

COMPLETED_SET_PATTERN = re.compile(
    r"^\s*(?:done,\s*)?(?:i\s+)?got\s+(?P<actual_reps>\d+)\s*$",
    re.IGNORECASE,
)

COMPLETED_EXERCISE_SUMMARY_PATTERN = re.compile(
    r"^\s*(?P<relative_date>yesterday)\s+i\s+did\s+"
    r"(?P<exercise_name>[A-Za-z][A-Za-z\s-]*)\s+for\s+"
    r"(?P<set_count>\d+)\s+sets?\s+of\s+"
    r"(?P<reps_per_set>\d+)\s*,\s*"
    r"(?P<weight>\d+(?:\.\d+)?)\s+"
    r"(?P<weight_unit>pounds?|lbs?|kilograms?|kgs?)\s*$",
    re.IGNORECASE,
)


def parse_workout_text(text: str) -> ParsedWorkoutEvent:
    normalized_text = text.strip()
    completed_summary_match = COMPLETED_EXERCISE_SUMMARY_PATTERN.match(normalized_text)
    if completed_summary_match:
        reps_per_set = int(completed_summary_match.group("reps_per_set"))
        return ParsedWorkoutEvent(
            exercise_name=completed_summary_match.group("exercise_name").strip().title(),
            weight=float(completed_summary_match.group("weight")),
            weight_unit=_normalize_weight_unit(
                completed_summary_match.group("weight_unit")
            ),
            target_reps=reps_per_set,
            actual_reps=reps_per_set,
            relative_date=completed_summary_match.group("relative_date").lower(),
            set_count=int(completed_summary_match.group("set_count")),
            reps_per_set=reps_per_set,
            event_type="log_completed_exercise_summary",
        )

    planned_match = PLANNED_SET_WITH_EXERCISE_PATTERN.match(normalized_text)
    if planned_match:
        return ParsedWorkoutEvent(
            exercise_name=planned_match.group("exercise_name").strip(),
            weight=float(planned_match.group("weight")),
            weight_unit=_normalize_weight_unit(planned_match.group("weight_unit")),
            target_reps=int(planned_match.group("target_reps")),
            actual_reps=None,
            event_type="planned_set",
        )

    completed_match = COMPLETED_SET_PATTERN.match(normalized_text)
    if completed_match:
        return ParsedWorkoutEvent(
            exercise_name=None,
            weight=None,
            weight_unit=None,
            target_reps=None,
            actual_reps=int(completed_match.group("actual_reps")),
            event_type="set_result",
        )

    return ParsedWorkoutEvent(
        exercise_name=None,
        weight=None,
        weight_unit=None,
        target_reps=None,
        actual_reps=None,
        event_type="unknown",
    )


def _normalize_weight_unit(unit: str) -> str:
    if unit is None:
        return "lb"
    normalized = unit.lower()
    if normalized in {"pound", "pounds", "lb", "lbs"}:
        return "lb"
    if normalized in {"kilogram", "kilograms", "kg", "kgs"}:
        return "kg"
    return normalized

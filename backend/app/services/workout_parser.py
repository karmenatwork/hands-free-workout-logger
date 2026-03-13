import re

from backend.app.schemas.workout import ParsedWorkoutEvent

PLANNED_SET_WITH_UNIT_PATTERN = re.compile(
    r"^\s*(?P<exercise_name>[A-Za-z][A-Za-z\s-]*)\s+"
    r"(?P<weight>\d+(?:\.\d+)?)\s+"
    r"(?P<weight_unit>pounds?|lbs?|kilograms?|kgs?)\s+for\s+"
    r"(?P<target_reps>\d+)\s+reps?\s*$",
    re.IGNORECASE,
)

PLANNED_SET_SHORT_PATTERN = re.compile(
    r"^\s*(?P<exercise_name>[A-Za-z][A-Za-z\s-]*)\s+"
    r"(?P<weight>\d+(?:\.\d+)?)\s+for\s+"
    r"(?P<target_reps>\d+)\s*$",
    re.IGNORECASE,
)

COMPLETED_SET_PATTERN = re.compile(
    r"^\s*done,\s*got\s+(?P<actual_reps>\d+)\s*$",
    re.IGNORECASE,
)


def parse_workout_text(text: str) -> ParsedWorkoutEvent:
    normalized_text = text.strip()
    planned_match = PLANNED_SET_WITH_UNIT_PATTERN.match(normalized_text)
    if planned_match:
        return ParsedWorkoutEvent(
            exercise_name=planned_match.group("exercise_name").strip(),
            weight=float(planned_match.group("weight")),
            weight_unit=_normalize_weight_unit(planned_match.group("weight_unit")),
            target_reps=int(planned_match.group("target_reps")),
            actual_reps=None,
            event_type="planned_set",
        )

    planned_short_match = PLANNED_SET_SHORT_PATTERN.match(normalized_text)
    if planned_short_match:
        return ParsedWorkoutEvent(
            exercise_name=planned_short_match.group("exercise_name").strip(),
            weight=float(planned_short_match.group("weight")),
            weight_unit="lb",
            target_reps=int(planned_short_match.group("target_reps")),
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
    normalized = unit.lower()
    if normalized in {"pound", "pounds", "lb", "lbs"}:
        return "lb"
    if normalized in {"kilogram", "kilograms", "kg", "kgs"}:
        return "kg"
    return normalized

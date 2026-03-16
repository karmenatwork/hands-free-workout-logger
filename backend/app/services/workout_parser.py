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

REPEATED_COMPLETED_SUMMARY_PATTERN = re.compile(
    r"^\s*(?P<set_count>\d+)\s+"
    r"(?P<exercise_name>[A-Za-z][A-Za-z\s-]*)\s*,\s*"
    r"(?P<reps_per_set>\d+)\s+reps?\s+each\s*$",
    re.IGNORECASE,
)


def parse_workout_text(text: str) -> ParsedWorkoutEvent:
    normalized_text = normalize_workout_text(text)
    intent = detect_intent(normalized_text)
    return _extract_event(normalized_text, intent)


def normalize_workout_text(text: str) -> str:
    return text.strip()


def detect_intent(text: str) -> str:
    lowered_text = text.lower()
    if _looks_like_completed_exercise_summary(lowered_text):
        return "log_completed_exercise_summary"
    if _looks_like_completed_set(lowered_text):
        return "set_result"
    if _looks_like_planned_set(lowered_text):
        return "planned_set"
    return "unknown"


def _extract_event(text: str, intent: str) -> ParsedWorkoutEvent:
    if intent == "log_completed_exercise_summary":
        return _extract_completed_exercise_summary(text)
    if intent == "planned_set":
        return _extract_planned_set(text)
    if intent == "set_result":
        return _extract_completed_set(text)
    return _build_unknown_event()


def _extract_completed_exercise_summary(text: str) -> ParsedWorkoutEvent:
    summary_fields = _extract_summary_fields(text)
    if summary_fields is None:
        return _build_unknown_event()
    return ParsedWorkoutEvent(**summary_fields, event_type="log_completed_exercise_summary")


def _extract_planned_set(text: str) -> ParsedWorkoutEvent:
    planned_match = PLANNED_SET_WITH_EXERCISE_PATTERN.match(text)
    if planned_match is None:
        return _build_unknown_event()

    return ParsedWorkoutEvent(
        exercise_name=planned_match.group("exercise_name").strip(),
        weight=float(planned_match.group("weight")),
        weight_unit=_normalize_weight_unit(planned_match.group("weight_unit")),
        target_reps=int(planned_match.group("target_reps")),
        actual_reps=None,
        event_type="planned_set",
    )


def _extract_completed_set(text: str) -> ParsedWorkoutEvent:
    completed_match = COMPLETED_SET_PATTERN.match(text)
    if completed_match is None:
        return _build_unknown_event()

    return ParsedWorkoutEvent(
        exercise_name=None,
        weight=None,
        weight_unit=None,
        target_reps=None,
        actual_reps=int(completed_match.group("actual_reps")),
        event_type="set_result",
    )


def _build_unknown_event() -> ParsedWorkoutEvent:
    return ParsedWorkoutEvent(
        exercise_name=None,
        weight=None,
        weight_unit=None,
        target_reps=None,
        actual_reps=None,
        event_type="unknown",
    )


def _extract_summary_fields(text: str) -> dict | None:
    completed_summary_match = COMPLETED_EXERCISE_SUMMARY_PATTERN.match(text)
    if completed_summary_match is not None:
        return _build_summary_fields(
            exercise_name=completed_summary_match.group("exercise_name"),
            set_count=completed_summary_match.group("set_count"),
            reps_per_set=completed_summary_match.group("reps_per_set"),
            weight=completed_summary_match.group("weight"),
            weight_unit=completed_summary_match.group("weight_unit"),
            relative_date=completed_summary_match.group("relative_date"),
            singularize_exercise=False,
        )

    repeated_summary_match = REPEATED_COMPLETED_SUMMARY_PATTERN.match(text)
    if repeated_summary_match is not None:
        return _build_summary_fields(
            exercise_name=repeated_summary_match.group("exercise_name"),
            set_count=repeated_summary_match.group("set_count"),
            reps_per_set=repeated_summary_match.group("reps_per_set"),
            weight=None,
            weight_unit=None,
            relative_date=None,
            singularize_exercise=True,
        )

    return None


def _build_summary_fields(
    *,
    exercise_name: str,
    set_count: str,
    reps_per_set: str,
    weight: str | None,
    weight_unit: str | None,
    relative_date: str | None,
    singularize_exercise: bool,
) -> dict:
    normalized_exercise_name = (
        _normalize_exercise_name(exercise_name)
        if singularize_exercise
        else exercise_name.strip().title()
    )
    normalized_reps = int(reps_per_set)
    return {
        "exercise_name": normalized_exercise_name,
        "weight": float(weight) if weight is not None else None,
        "weight_unit": _normalize_weight_unit(weight_unit) if weight_unit else None,
        "target_reps": normalized_reps,
        "actual_reps": normalized_reps,
        "relative_date": relative_date.lower() if relative_date else None,
        "set_count": int(set_count),
        "reps_per_set": normalized_reps,
    }


def _looks_like_completed_exercise_summary(text: str) -> bool:
    return (
        (
            "yesterday" in text
            and "i did" in text
            and "sets of" in text
            and _contains_weight_unit(text)
        )
        or ("each" in text and "reps" in text and any(character.isdigit() for character in text))
    )


def _normalize_exercise_name(exercise_name: str) -> str:
    normalized = exercise_name.strip().title()
    if normalized.endswith("s") and not normalized.endswith("ss"):
        return normalized[:-1]
    return normalized


def _looks_like_completed_set(text: str) -> bool:
    return (
        ("got" in text or "done" in text or "completed" in text)
        and any(character.isdigit() for character in text)
    )


def _looks_like_planned_set(text: str) -> bool:
    return " for " in text and any(character.isdigit() for character in text)


def _contains_weight_unit(text: str) -> bool:
    return any(unit in text for unit in ("pound", "pounds", "lb", "lbs", "kg", "kgs"))


def _normalize_weight_unit(unit: str) -> str:
    if unit is None:
        return "lb"
    normalized = unit.lower()
    if normalized in {"pound", "pounds", "lb", "lbs"}:
        return "lb"
    if normalized in {"kilogram", "kilograms", "kg", "kgs"}:
        return "kg"
    return normalized

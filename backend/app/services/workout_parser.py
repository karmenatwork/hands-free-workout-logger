import re

from backend.app.schemas.workout import ParsedWorkoutEvent

LOG_SET_PLAN_WITH_EXERCISE_PATTERN = re.compile(
    r"^\s*(?P<exercise_name>[A-Za-z][A-Za-z\s-]*)\s*,?\s*"
    r"(?P<weight>\d+(?:\.\d+)?)\s+"
    r"(?:(?P<weight_unit>pounds?|lbs?|kilograms?|kgs?)\s+)?for\s+"
    r"(?P<target_reps>\d+)(?:\s+reps?)?\s*$",
    re.IGNORECASE,
)

COMPLETE_SET_PATTERN = re.compile(
    r"^\s*(?:done,\s*)?(?:i\s+)?got\s+(?P<actual_reps>\d+)\s*$",
    re.IGNORECASE,
)

def parse_workout_text(text: str) -> ParsedWorkoutEvent:
    normalized_text = normalize_workout_text(text)
    intent = detect_intent(normalized_text)
    return _extract_intent(normalized_text, intent)


def normalize_workout_text(text: str) -> str:
    return text.strip()


def detect_intent(text: str) -> str:
    lowered_text = text.lower()
    if _looks_like_completed_exercise_summary(lowered_text):
        return "log_completed_exercise_summary"
    if _looks_like_complete_set(lowered_text):
        return "complete_set"
    if _looks_like_log_set_plan(lowered_text):
        return "log_set_plan"
    return "unknown"


def _extract_intent(text: str, intent: str) -> ParsedWorkoutEvent:
    if intent == "log_completed_exercise_summary":
        return _extract_completed_exercise_summary(text)
    if intent == "log_set_plan":
        return _extract_log_set_plan(text)
    if intent == "complete_set":
        return _extract_complete_set(text)
    return _build_unknown_event()


def _extract_completed_exercise_summary(text: str) -> ParsedWorkoutEvent:
    summary_fields = _extract_summary_fields(text)
    if summary_fields is None:
        return _build_unknown_event()
    return ParsedWorkoutEvent(**summary_fields, intent="log_completed_exercise_summary")


def _extract_log_set_plan(text: str) -> ParsedWorkoutEvent:
    planned_match = LOG_SET_PLAN_WITH_EXERCISE_PATTERN.match(text)
    if planned_match is None:
        return _build_unknown_event()

    return ParsedWorkoutEvent(
        exercise_name=planned_match.group("exercise_name").strip(),
        weight=float(planned_match.group("weight")),
        weight_unit=_normalize_weight_unit(planned_match.group("weight_unit")),
        target_reps=int(planned_match.group("target_reps")),
        actual_reps=None,
        intent="log_set_plan",
    )


def _extract_complete_set(text: str) -> ParsedWorkoutEvent:
    completed_match = COMPLETE_SET_PATTERN.match(text)
    if completed_match is None:
        return _build_unknown_event()

    return ParsedWorkoutEvent(
        exercise_name=None,
        weight=None,
        weight_unit=None,
        target_reps=None,
        actual_reps=int(completed_match.group("actual_reps")),
        intent="complete_set",
    )


def _build_unknown_event() -> ParsedWorkoutEvent:
    return ParsedWorkoutEvent(
        exercise_name=None,
        weight=None,
        weight_unit=None,
        target_reps=None,
        actual_reps=None,
        intent="unknown",
    )


def _extract_summary_fields(text: str) -> dict | None:
    lowered_text = text.lower()
    numbers = re.findall(r"\d+(?:\.\d+)?", text)

    if "yesterday" in lowered_text and "i did" in lowered_text and "sets" in lowered_text:
        if len(numbers) < 2:
            return None

        exercise_name = _extract_summary_exercise_name(text, has_relative_prefix=True)
        if not exercise_name:
            return None

        weight = numbers[2] if _contains_weight_unit(lowered_text) and len(numbers) >= 3 else None
        weight_unit = _extract_weight_unit(lowered_text) if weight is not None else None
        return _build_summary_fields(
            exercise_name=exercise_name,
            set_count=numbers[0],
            reps_per_set=numbers[1],
            weight=weight,
            weight_unit=weight_unit,
            relative_date="yesterday",
            singularize_exercise=False,
        )

    if "each" in lowered_text and "reps" in lowered_text and len(numbers) >= 2:
        exercise_name = _extract_summary_exercise_name(text, has_relative_prefix=False)
        if not exercise_name:
            return None

        weight = numbers[2] if _contains_weight_unit(lowered_text) and len(numbers) >= 3 else None
        weight_unit = _extract_weight_unit(lowered_text) if weight is not None else None

        return _build_summary_fields(
            exercise_name=exercise_name,
            set_count=numbers[0],
            reps_per_set=numbers[1],
            weight=weight,
            weight_unit=weight_unit,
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


def _extract_summary_exercise_name(text: str, *, has_relative_prefix: bool) -> str | None:
    working_text = text.strip()

    if has_relative_prefix:
        lowered_text = working_text.lower()
        prefix = "i did"
        prefix_index = lowered_text.find(prefix)
        if prefix_index == -1:
            return None
        working_text = working_text[prefix_index + len(prefix) :]

    lowered_working_text = working_text.lower()
    cutoff_markers = [" for ", " reps", " each", " pounds", " lbs", " kilograms", " kgs"]
    cutoff_indexes = [
        lowered_working_text.find(marker)
        for marker in cutoff_markers
        if lowered_working_text.find(marker) != -1
    ]
    cutoff_index = min(cutoff_indexes) if cutoff_indexes else len(working_text)
    exercise_name = working_text[:cutoff_index]

    exercise_name = re.sub(r"\d+(?:\.\d+)?", " ", exercise_name)
    exercise_name = re.sub(r"[,]+", " ", exercise_name)
    exercise_name = re.sub(r"\b(?:sets?|of)\b", " ", exercise_name, flags=re.IGNORECASE)
    exercise_name = re.sub(r"\s+", " ", exercise_name).strip(" ,-")

    return exercise_name or None


def _looks_like_completed_exercise_summary(text: str) -> bool:
    return (
        (
            "yesterday" in text
            and "i did" in text
            and "sets" in text
            and _contains_weight_unit(text)
        )
        or ("each" in text and "reps" in text and any(character.isdigit() for character in text))
    )


def _normalize_exercise_name(exercise_name: str) -> str:
    normalized = exercise_name.strip().title()
    if normalized.endswith("s") and not normalized.endswith("ss"):
        return normalized[:-1]
    return normalized


def _looks_like_complete_set(text: str) -> bool:
    return (
        ("got" in text or "done" in text or "completed" in text)
        and any(character.isdigit() for character in text)
    )


def _looks_like_log_set_plan(text: str) -> bool:
    return " for " in text and any(character.isdigit() for character in text)


def _contains_weight_unit(text: str) -> bool:
    return any(unit in text for unit in ("pound", "pounds", "lb", "lbs", "kg", "kgs"))


def _extract_weight_unit(text: str) -> str | None:
    for unit in ("pounds", "pound", "lbs", "lb", "kilograms", "kgs", "kg"):
        if unit in text:
            return unit
    return None


def _normalize_weight_unit(unit: str) -> str:
    if unit is None:
        return "lb"
    normalized = unit.lower()
    if normalized in {"pound", "pounds", "lb", "lbs"}:
        return "lb"
    if normalized in {"kilogram", "kilograms", "kg", "kgs"}:
        return "kg"
    return normalized

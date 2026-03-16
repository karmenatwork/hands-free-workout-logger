from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from backend.app.services.workout_parser import detect_intent, parse_workout_text


def test_parse_planned_set_with_pounds() -> None:
    result = parse_workout_text("Squat, 100 pounds for 10")

    assert result.exercise_name == "Squat"
    assert result.weight == 100.0
    assert result.weight_unit == "lb"
    assert result.target_reps == 10
    assert result.actual_reps is None
    assert result.event_type == "planned_set"


def test_parse_planned_set_with_short_format() -> None:
    result = parse_workout_text("Bench 135 for 8")

    assert result.exercise_name == "Bench"
    assert result.weight == 135.0
    assert result.weight_unit == "lb"
    assert result.target_reps == 8
    assert result.actual_reps is None
    assert result.event_type == "planned_set"


def test_parse_completed_set() -> None:
    result = parse_workout_text("I got 8")

    assert result.exercise_name is None
    assert result.weight is None
    assert result.weight_unit is None
    assert result.target_reps is None
    assert result.actual_reps == 8
    assert result.event_type == "set_result"


def test_parse_completed_exercise_summary() -> None:
    result = parse_workout_text(
        "Yesterday I did dumbbell lateral raise for 3 sets of 8, 15 pounds"
    )

    assert result.relative_date == "yesterday"
    assert result.exercise_name == "Dumbbell Lateral Raise"
    assert result.set_count == 3
    assert result.reps_per_set == 8
    assert result.weight == 15.0
    assert result.weight_unit == "lb"
    assert result.target_reps == 8
    assert result.actual_reps == 8
    assert result.event_type == "log_completed_exercise_summary"


def test_parse_repeated_completed_summary_without_weight() -> None:
    result = parse_workout_text("2 Squats, 10 reps each")

    assert result.relative_date is None
    assert result.exercise_name == "Squat"
    assert result.set_count == 2
    assert result.reps_per_set == 10
    assert result.weight is None
    assert result.weight_unit is None
    assert result.target_reps == 10
    assert result.actual_reps == 10
    assert result.event_type == "log_completed_exercise_summary"


def test_parse_unknown_text() -> None:
    result = parse_workout_text("This is not a supported workout phrase")

    assert result.exercise_name is None
    assert result.weight is None
    assert result.weight_unit is None
    assert result.target_reps is None
    assert result.actual_reps is None
    assert result.event_type == "unknown"


def test_detect_intent_for_supported_inputs() -> None:
    assert detect_intent("Squat, 100 pounds for 10") == "planned_set"
    assert detect_intent("I got 8") == "set_result"
    assert (
        detect_intent(
            "Yesterday I did dumbbell lateral raise for 3 sets of 8, 15 pounds"
        )
        == "log_completed_exercise_summary"
    )
    assert detect_intent("2 Squats, 10 reps each") == "log_completed_exercise_summary"
    assert detect_intent("Please log a thing I did earlier") == "unknown"

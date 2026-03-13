from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from backend.app.services.workout_parser import parse_workout_text


def test_parse_planned_set_with_pounds() -> None:
    result = parse_workout_text("Squat 100 pounds for 10 reps")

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
    result = parse_workout_text("Done, got 9")

    assert result.exercise_name is None
    assert result.weight is None
    assert result.weight_unit is None
    assert result.target_reps is None
    assert result.actual_reps == 9
    assert result.event_type == "set_result"


def test_parse_unknown_text() -> None:
    result = parse_workout_text("This is not a supported workout phrase")

    assert result.exercise_name is None
    assert result.weight is None
    assert result.weight_unit is None
    assert result.target_reps is None
    assert result.actual_reps is None
    assert result.event_type == "unknown"

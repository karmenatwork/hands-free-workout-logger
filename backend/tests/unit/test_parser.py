from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from backend.app.services.workout_parser import detect_intent, parse_workout_text


def test_parse_log_set_plan_with_pounds() -> None:
    result = parse_workout_text("Squat, 100 pounds for 10")

    assert result.exercise_name == "Squat"
    assert result.weight == 100.0
    assert result.weight_unit == "lb"
    assert result.target_reps == 10
    assert result.actual_reps is None
    assert result.intent == "log_set_plan"


def test_parse_log_set_plan_with_short_format() -> None:
    result = parse_workout_text("Bench 135 for 8")

    assert result.exercise_name == "Bench"
    assert result.weight == 135.0
    assert result.weight_unit == "lb"
    assert result.target_reps == 8
    assert result.actual_reps is None
    assert result.intent == "log_set_plan"


def test_parse_complete_set() -> None:
    result = parse_workout_text("I got 8")

    assert result.exercise_name is None
    assert result.weight is None
    assert result.weight_unit is None
    assert result.target_reps is None
    assert result.actual_reps == 8
    assert result.intent == "complete_set"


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
    assert result.intent == "log_completed_exercise_summary"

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
    assert result.intent == "log_completed_exercise_summary"
    
    result = parse_workout_text(
        "Yesterday I did dumbbell lateral raise for 3 sets of 8"
    )
    assert result.relative_date == "yesterday"
    assert result.exercise_name == "Dumbbell Lateral Raise"
    assert result.set_count == 3
    assert result.weight is None
    assert result.weight_unit is None
    assert result.target_reps == 8
    assert result.actual_reps == 8
    assert result.intent == "log_completed_exercise_summary"


def test_parse_count_first_summary_for_lateral_raises() -> None:
    result = parse_workout_text("3 lateral raises, 12 reps each")

    assert result.relative_date is None
    assert result.exercise_name == "Lateral Raise"
    assert result.set_count == 3
    assert result.reps_per_set == 12
    assert result.weight is None
    assert result.weight_unit is None
    assert result.intent == "log_completed_exercise_summary"


def test_parse_count_first_summary_with_weight() -> None:
    result = parse_workout_text("4 dumbbell curls, 8 reps each, 20 pounds")

    assert result.relative_date is None
    assert result.exercise_name == "Dumbbell Curl"
    assert result.set_count == 4
    assert result.reps_per_set == 8
    assert result.weight == 20.0
    assert result.weight_unit == "lb"
    assert result.target_reps == 8
    assert result.actual_reps == 8
    assert result.intent == "log_completed_exercise_summary"


def test_parse_completed_summary_with_looser_rule_based_phrase() -> None:
    result = parse_workout_text(
        "Yesterday I did dumbbell lateral raise 3 sets 8 reps 15 pounds"
    )

    assert result.relative_date == "yesterday"
    assert result.exercise_name == "Dumbbell Lateral Raise"
    assert result.set_count == 3
    assert result.reps_per_set == 8
    assert result.weight == 15.0
    assert result.weight_unit == "lb"
    assert result.intent == "log_completed_exercise_summary"


def test_parse_repeated_summary_without_comma() -> None:
    result = parse_workout_text("2 Squats 10 reps each")

    assert result.exercise_name == "Squat"
    assert result.set_count == 2
    assert result.reps_per_set == 10
    assert result.weight is None
    assert result.intent == "log_completed_exercise_summary"

def test_parse_incomplete_summary_without_reps_returns_unknown() -> None:
    result = parse_workout_text("I did squats for 3 sets")

    assert result.intent == "unknown"
    assert result.exercise_name is None
    assert result.set_count is None
    assert result.reps_per_set is None


def test_parse_unknown_text() -> None:
    result = parse_workout_text("This is not a supported workout phrase")

    assert result.exercise_name is None
    assert result.weight is None
    assert result.weight_unit is None
    assert result.target_reps is None
    assert result.actual_reps is None
    assert result.intent == "unknown"


def test_detect_intent_for_supported_inputs() -> None:
    assert detect_intent("Squat, 100 pounds for 10") == "log_set_plan"
    assert detect_intent("I got 8") == "complete_set"
    assert detect_intent("done 8") == "unknown"
    assert detect_intent("completed 8") == "unknown"
    assert (
        detect_intent(
            "Yesterday I did dumbbell lateral raise for 3 sets of 8, 15 pounds"
        )
        == "log_completed_exercise_summary"
    )
    assert (
        detect_intent("Yesterday I did squats for 3 sets of 8")
        == "log_completed_exercise_summary"
    )
    assert detect_intent("2 Squats, 10 reps each") == "log_completed_exercise_summary"
    assert detect_intent("Please log a thing I did earlier") == "unknown"

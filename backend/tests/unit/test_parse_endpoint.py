from pathlib import Path
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from backend.app.main import app

client = TestClient(app)


def test_parse_endpoint_returns_structured_result() -> None:
    response = client.post("/api/workouts/parse", json={"text": "Bench 135 for 8"})

    assert response.status_code == 200
    assert response.json() == {
        "exercise_name": "Bench",
        "weight": 135.0,
        "weight_unit": "lb",
        "target_reps": 8,
        "actual_reps": None,
        "relative_date": None,
        "set_count": None,
        "reps_per_set": None,
        "intent": "log_set_plan",
    }


def test_parse_endpoint_rejects_blank_text() -> None:
    response = client.post("/api/workouts/parse", json={"text": "   "})

    assert response.status_code == 422
    assert response.json()["detail"][0]["msg"] == "Value error, text must not be blank"


def test_parse_endpoint_returns_clean_error_for_unknown_text() -> None:
    response = client.post(
        "/api/workouts/parse",
        json={"text": "Please log a thing I did earlier"},
    )

    assert response.status_code == 422
    assert response.json() == {
        "detail": (
            "Unsupported workout text format. Try phrases like "
            "'Squat, 100 pounds for 10', 'I got 8', or "
            "'Yesterday I did dumbbell lateral raise for 3 sets of 8, 15 pounds', "
            "or '2 Squats, 10 reps each'."
        )
    }


def test_parse_endpoint_supports_completed_summary() -> None:
    response = client.post(
        "/api/workouts/parse",
        json={
            "text": "Yesterday I did dumbbell lateral raise for 3 sets of 8, 15 pounds"
        },
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "log_completed_exercise_summary"
    assert response.json()["set_count"] == 3
    assert response.json()["exercise_name"] == "Dumbbell Lateral Raise"


def test_parse_endpoint_supports_repeated_summary_without_weight() -> None:
    response = client.post(
        "/api/workouts/parse",
        json={"text": "2 Squats, 10 reps each"},
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "log_completed_exercise_summary"
    assert response.json()["set_count"] == 2
    assert response.json()["exercise_name"] == "Squat"
    assert response.json()["weight"] is None


def test_parse_endpoint_supports_yesterday_summary_without_weight() -> None:
    response = client.post(
        "/api/workouts/parse",
        json={"text": "Yesterday I did squats for 3 sets of 8"},
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "log_completed_exercise_summary"
    assert response.json()["set_count"] == 3
    assert response.json()["exercise_name"] == "Squats"
    assert response.json()["weight"] is None


def test_parse_endpoint_rejects_incomplete_summary_without_reps() -> None:
    response = client.post("/api/workouts/parse", json={"text": "I did squats for 3 sets"})

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "Unsupported workout text format. Try phrases like "
        "'Squat, 100 pounds for 10', 'I got 8', or "
        "'Yesterday I did dumbbell lateral raise for 3 sets of 8, 15 pounds', "
        "or '2 Squats, 10 reps each'."
    )

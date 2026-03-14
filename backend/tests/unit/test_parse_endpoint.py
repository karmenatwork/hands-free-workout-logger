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
        "event_type": "planned_set",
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
            "'Squat 100 pounds for 10 reps' or 'Done, got 9'."
        )
    }

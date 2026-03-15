from pathlib import Path
import sys

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from backend.app.core.database import get_db
from backend.app.main import app
from backend.app.models.base import Base
from backend.app.models.workout_session import WorkoutSession
from backend.app.models.workout_set import WorkoutSet


def test_session_event_creates_workout_set(tmp_path) -> None:
    client, session_factory = _build_test_client(tmp_path / "create.db")

    with session_factory() as db:
        workout_session = WorkoutSession(title="Leg Day")
        db.add(workout_session)
        db.commit()
        db.refresh(workout_session)
        session_id = workout_session.id

    response = client.post(
        f"/api/sessions/{session_id}/events",
        json={"text": "Squat 100 pounds for 10 reps"},
    )

    assert response.status_code == 200
    assert response.json()["exercise_name"] == "Squat"
    assert response.json()["set_number"] == 1
    assert response.json()["target_reps"] == 10
    assert response.json()["actual_reps"] is None
    assert response.json()["created_from_text"] is True


def test_session_event_completion_updates_latest_incomplete_set(tmp_path) -> None:
    client, session_factory = _build_test_client(tmp_path / "complete.db")

    with session_factory() as db:
        workout_session = WorkoutSession(title="Push Day")
        db.add(workout_session)
        db.commit()
        db.refresh(workout_session)

        completed_set = WorkoutSet(
            session_id=workout_session.id,
            exercise_name="Bench",
            set_number=1,
            weight=135.0,
            weight_unit="lb",
            target_reps=8,
            actual_reps=8,
            created_from_text=True,
        )
        incomplete_set = WorkoutSet(
            session_id=workout_session.id,
            exercise_name="Bench",
            set_number=2,
            weight=135.0,
            weight_unit="lb",
            target_reps=8,
            actual_reps=None,
            created_from_text=True,
        )
        db.add_all([completed_set, incomplete_set])
        db.commit()
        db.refresh(incomplete_set)
        session_id = workout_session.id
        incomplete_set_id = incomplete_set.id

    response = client.post(
        f"/api/sessions/{session_id}/events",
        json={"text": "Done, got 7"},
    )

    assert response.status_code == 200
    assert response.json()["id"] == incomplete_set_id
    assert response.json()["actual_reps"] == 7


def test_session_event_returns_conflict_when_no_incomplete_set_exists(tmp_path) -> None:
    client, session_factory = _build_test_client(tmp_path / "conflict.db")

    with session_factory() as db:
        workout_session = WorkoutSession(title="Pull Day")
        db.add(workout_session)
        db.commit()
        db.refresh(workout_session)
        session_id = workout_session.id

    response = client.post(
        f"/api/sessions/{session_id}/events",
        json={"text": "Done, got 9"},
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "No incomplete set found to update for this session."
    }


def _build_test_client(database_path: Path):
    engine = create_engine(
        f"sqlite:///{database_path}",
        connect_args={"check_same_thread": False},
    )
    testing_session_factory = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = testing_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    return client, testing_session_factory

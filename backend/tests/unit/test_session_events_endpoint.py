from pathlib import Path
import sys
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from backend.app.core.database import get_db
from backend.app.main import app
from backend.app.models.base import Base
from backend.app.models.workout_session import WorkoutSession
from backend.app.models.workout_set import WorkoutSet
from backend.app.services.session_event_service import _build_event_base_timestamp


def _stored_timestamp(value: datetime) -> datetime:
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def test_build_event_base_timestamp_uses_yesterday_with_current_local_time() -> None:
    now = datetime(2026, 3, 24, 11, 39, tzinfo=ZoneInfo("America/Los_Angeles"))

    result = _build_event_base_timestamp(
        user_timezone="America/Los_Angeles",
        relative_date="yesterday",
        now=now,
    )

    assert result == datetime(2026, 3, 23, 18, 39, tzinfo=timezone.utc)


def test_build_event_base_timestamp_uses_current_local_time_for_live_events() -> None:
    now = datetime(2026, 3, 24, 11, 39, tzinfo=ZoneInfo("America/Los_Angeles"))

    result = _build_event_base_timestamp(
        user_timezone="America/Los_Angeles",
        relative_date=None,
        now=now,
    )

    assert result == datetime(2026, 3, 24, 18, 39, tzinfo=timezone.utc)

def test_session_event_creates_workout_set(tmp_path) -> None:
    client, session_factory = _build_test_client(tmp_path / "create.db")

    with session_factory() as db:
        workout_session = WorkoutSession(
            title="Leg Day",
            user_timezone="America/Los_Angeles",
        )
        db.add(workout_session)
        db.commit()
        db.refresh(workout_session)
        session_id = workout_session.id

    response = client.post(
        f"/api/sessions/{session_id}/events",
        json={"text": "Squat, 100 pounds for 10"},
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Created 1 set"
    assert response.json()["parsed_event"]["intent"] == "log_set_plan"
    assert response.json()["updated_set"] is None
    assert len(response.json()["created_sets"]) == 1
    assert response.json()["created_sets"][0]["exercise_name"] == "Squat"
    assert response.json()["created_sets"][0]["set_number"] == 1
    assert response.json()["created_sets"][0]["target_reps"] == 10
    assert response.json()["created_sets"][0]["actual_reps"] is None
    assert response.json()["created_sets"][0]["created_from_text"] is True


def test_session_event_completion_updates_latest_incomplete_set(tmp_path) -> None:
    client, session_factory = _build_test_client(tmp_path / "complete.db")

    with session_factory() as db:
        workout_session = WorkoutSession(
            title="Push Day",
            user_timezone="America/Los_Angeles",
        )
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
        json={"text": "I got 7"},
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Updated last set"
    assert response.json()["parsed_event"]["intent"] == "complete_set"
    assert response.json()["created_sets"] == []
    assert response.json()["updated_set"]["id"] == incomplete_set_id
    assert response.json()["updated_set"]["actual_reps"] == 7


def test_session_event_returns_conflict_when_no_incomplete_set_exists(tmp_path) -> None:
    client, session_factory = _build_test_client(tmp_path / "conflict.db")

    with session_factory() as db:
        workout_session = WorkoutSession(
            title="Pull Day",
            user_timezone="America/Los_Angeles",
        )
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


def test_session_event_completion_updates_newest_incomplete_set(tmp_path) -> None:
    client, session_factory = _build_test_client(tmp_path / "newest-incomplete.db")

    with session_factory() as db:
        workout_session = WorkoutSession(
            title="Mixed Day",
            user_timezone="America/Los_Angeles",
        )
        db.add(workout_session)
        db.commit()
        db.refresh(workout_session)

        older_incomplete_set = WorkoutSet(
            session_id=workout_session.id,
            timestamp=datetime(2026, 3, 24, 18, 0, tzinfo=timezone.utc),
            exercise_name="Bench",
            set_number=1,
            weight=135.0,
            weight_unit="lb",
            target_reps=8,
            actual_reps=None,
            created_from_text=True,
        )
        newer_incomplete_set = WorkoutSet(
            session_id=workout_session.id,
            timestamp=datetime(2026, 3, 24, 18, 5, tzinfo=timezone.utc),
            exercise_name="Squat",
            set_number=1,
            weight=185.0,
            weight_unit="lb",
            target_reps=5,
            actual_reps=None,
            created_from_text=True,
        )
        db.add_all([older_incomplete_set, newer_incomplete_set])
        db.commit()
        db.refresh(older_incomplete_set)
        db.refresh(newer_incomplete_set)
        session_id = workout_session.id
        older_incomplete_set_id = older_incomplete_set.id
        newer_incomplete_set_id = newer_incomplete_set.id

    response = client.post(
        f"/api/sessions/{session_id}/events",
        json={"text": "I got 7"},
    )

    assert response.status_code == 200
    assert response.json()["updated_set"]["id"] == newer_incomplete_set_id
    assert response.json()["updated_set"]["actual_reps"] == 7

    with session_factory() as db:
        older_incomplete_set = db.get(WorkoutSet, older_incomplete_set_id)
        newer_incomplete_set = db.get(WorkoutSet, newer_incomplete_set_id)

    assert older_incomplete_set is not None
    assert newer_incomplete_set is not None
    assert older_incomplete_set.actual_reps is None
    assert newer_incomplete_set.actual_reps == 7

def test_session_export_returns_csv(tmp_path) -> None:
    client, session_factory = _build_test_client(tmp_path / "export.db")

    with session_factory() as db:
        workout_session = WorkoutSession(
            title="Export Day",
            user_timezone="America/Los_Angeles",
        )
        db.add(workout_session)
        db.commit()
        db.refresh(workout_session)

        first_set = WorkoutSet(
            session_id=workout_session.id,
            exercise_name="Squat",
            set_number=1,
            weight=100.0,
            weight_unit="lb",
            target_reps=10,
            actual_reps=10,
            created_from_text=True,
        )
        second_set = WorkoutSet(
            session_id=workout_session.id,
            exercise_name="Squat",
            set_number=2,
            weight=110.0,
            weight_unit="lb",
            target_reps=8,
            actual_reps=7,
            created_from_text=True,
        )
        db.add_all([first_set, second_set])
        db.commit()
        session_id = workout_session.id

    response = client.get(f"/api/sessions/{session_id}/export.csv")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert response.headers["content-disposition"] == (
        f'attachment; filename="session-{session_id}-export.csv"'
    )
    assert response.text.startswith(
        "date,time,timezone,local_timestamp,exercise_name,set_number,weight,weight_unit,target_reps,actual_reps\n"
    )
    assert "America/Los_Angeles" in response.text
    assert "Squat,1,100.0,lb,10,10" in response.text
    assert "Squat,2,110.0,lb,8,7" in response.text


def test_create_and_get_session_returns_logs(tmp_path) -> None:
    client, session_factory = _build_test_client(tmp_path / "session-detail.db")

    create_response = client.post(
        "/api/sessions",
        json={
            "title": "Leg Day",
            "user_timezone": "America/Los_Angeles",
        },
    )

    assert create_response.status_code == 201
    session_id = create_response.json()["id"]
    assert create_response.json()["title"] == "Leg Day"
    assert create_response.json()["user_timezone"] == "America/Los_Angeles"
    assert create_response.json()["sets"] == []

    with session_factory() as db:
        workout_set = WorkoutSet(
            session_id=session_id,
            exercise_name="Squat",
            set_number=1,
            weight=100.0,
            weight_unit="lb",
            target_reps=10,
            actual_reps=9,
            created_from_text=True,
        )
        db.add(workout_set)
        db.commit()

    get_response = client.get(f"/api/sessions/{session_id}")

    assert get_response.status_code == 200
    assert get_response.json()["id"] == session_id
    assert get_response.json()["sets"][0]["exercise_name"] == "Squat"


def test_create_session_requires_user_timezone(tmp_path) -> None:
    client, _session_factory = _build_test_client(tmp_path / "session-missing-timezone.db")

    response = client.post("/api/sessions", json={"title": "Leg Day"})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "user_timezone"]


def test_completed_summary_expands_into_multiple_rows_and_exports(tmp_path) -> None:
    client, session_factory = _build_test_client(tmp_path / "summary.db")

    with session_factory() as db:
        workout_session = WorkoutSession(
            title="Summary Day",
            user_timezone="America/Los_Angeles",
        )
        db.add(workout_session)
        db.commit()
        db.refresh(workout_session)
        session_id = workout_session.id

    base_timestamp = datetime(2026, 3, 23, 18, 39, tzinfo=timezone.utc)
    with patch(
        "backend.app.services.session_event_service._build_event_base_timestamp",
        return_value=base_timestamp,
    ):
        response = client.post(
            f"/api/sessions/{session_id}/events",
            json={
                "text": "Yesterday I did dumbbell lateral raise for 3 sets of 8, 15 pounds"
            },
        )

    assert response.status_code == 200
    assert response.json()["message"] == "Logged 3 sets"
    assert response.json()["parsed_event"]["intent"] == "log_completed_exercise_summary"
    assert response.json()["updated_set"] is None
    assert len(response.json()["created_sets"]) == 3
    assert response.json()["created_sets"][-1]["exercise_name"] == "Dumbbell Lateral Raise"
    assert response.json()["created_sets"][-1]["set_number"] == 3
    assert response.json()["created_sets"][-1]["actual_reps"] == 8

    get_response = client.get(f"/api/sessions/{session_id}")
    assert get_response.status_code == 200
    assert len(get_response.json()["sets"]) == 3
    assert [item["set_number"] for item in get_response.json()["sets"]] == [1, 2, 3]
    assert all(item["target_reps"] == 8 for item in get_response.json()["sets"])
    assert all(item["actual_reps"] == 8 for item in get_response.json()["sets"])
    assert all(item["weight"] == 15.0 for item in get_response.json()["sets"])

    with session_factory() as db:
        created_sets = (
            db.query(WorkoutSet)
            .filter(WorkoutSet.session_id == session_id)
            .order_by(WorkoutSet.timestamp.asc(), WorkoutSet.id.asc())
            .all()
        )

    assert len(created_sets) == 3
    assert created_sets[0].timestamp == _stored_timestamp(base_timestamp)
    assert created_sets[1].timestamp == _stored_timestamp(base_timestamp + timedelta(minutes=1))
    assert created_sets[2].timestamp == _stored_timestamp(base_timestamp + timedelta(minutes=2))

    csv_response = client.get(f"/api/sessions/{session_id}/export.csv")
    assert csv_response.status_code == 200
    assert csv_response.text.count("Dumbbell Lateral Raise") == 3
    assert (
        "2026-03-23,11:39:00,America/Los_Angeles,2026-03-23T11:39:00-07:00,"
        "Dumbbell Lateral Raise,1,15.0,lb,8,8"
    ) in csv_response.text
    assert (
        "2026-03-23,11:40:00,America/Los_Angeles,2026-03-23T11:40:00-07:00,"
        "Dumbbell Lateral Raise,2,15.0,lb,8,8"
    ) in csv_response.text
    assert (
        "2026-03-23,11:41:00,America/Los_Angeles,2026-03-23T11:41:00-07:00,"
        "Dumbbell Lateral Raise,3,15.0,lb,8,8"
    ) in csv_response.text


def test_repeated_summary_without_weight_expands_into_multiple_rows(tmp_path) -> None:
    client, session_factory = _build_test_client(tmp_path / "repeat-summary.db")

    with session_factory() as db:
        workout_session = WorkoutSession(
            title="Bodyweight Day",
            user_timezone="America/Los_Angeles",
        )
        db.add(workout_session)
        db.commit()
        db.refresh(workout_session)
        session_id = workout_session.id

    base_timestamp = datetime(2026, 3, 24, 18, 39, tzinfo=timezone.utc)

    with patch(
        "backend.app.services.session_event_service._build_event_base_timestamp",
        return_value=base_timestamp,
    ):
        response = client.post(
            f"/api/sessions/{session_id}/events",
            json={"text": "2 Squats, 10 reps each"},
        )

    assert response.status_code == 200
    assert response.json()["message"] == "Logged 2 sets"
    assert response.json()["parsed_event"]["intent"] == "log_completed_exercise_summary"
    assert response.json()["updated_set"] is None
    assert len(response.json()["created_sets"]) == 2
    assert response.json()["created_sets"][-1]["exercise_name"] == "Squat"
    assert response.json()["created_sets"][-1]["set_number"] == 2
    assert response.json()["created_sets"][-1]["weight"] is None
    assert response.json()["created_sets"][-1]["actual_reps"] == 10

    get_response = client.get(f"/api/sessions/{session_id}")
    assert get_response.status_code == 200
    assert len(get_response.json()["sets"]) == 2
    assert [item["set_number"] for item in get_response.json()["sets"]] == [1, 2]
    assert all(item["exercise_name"] == "Squat" for item in get_response.json()["sets"])
    assert all(item["weight"] is None for item in get_response.json()["sets"])
    assert all(item["actual_reps"] == 10 for item in get_response.json()["sets"])

    csv_response = client.get(f"/api/sessions/{session_id}/export.csv")
    assert csv_response.status_code == 200
    assert (
        "2026-03-24,11:39:00,America/Los_Angeles,2026-03-24T11:39:00-07:00,"
        "Squat,1,,,10,10"
    ) in csv_response.text
    assert (
        "2026-03-24,11:40:00,America/Los_Angeles,2026-03-24T11:40:00-07:00,"
        "Squat,2,,,10,10"
    ) in csv_response.text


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

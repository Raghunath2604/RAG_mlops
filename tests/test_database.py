import sqlite3

from api import database


def test_prediction_events_round_trip_through_sqlite(tmp_path, monkeypatch):
    database_path = tmp_path / "predictions.db"
    monkeypatch.setattr(database, "DATABASE_PATH", database_path)

    prediction_id = database.save_prediction_event(
        features={"latitude": 12.9716, "longitude": 77.5946, "temperature_2m": 24.0},
        prediction=0,
        precipitation_probability=0.2,
        source="pytest",
        metadata={"provider": "test"},
    )

    assert prediction_id == 1
    assert database.database_health()["prediction_events"] == 1

    recent = database.recent_predictions(limit=1)
    assert recent[0]["id"] == 1
    assert recent[0]["source"] == "pytest"
    assert recent[0]["features"]["latitude"] == 12.9716
    assert recent[0]["metadata"] == {"provider": "test"}

    with sqlite3.connect(database_path) as connection:
        count = connection.execute("SELECT COUNT(*) FROM prediction_events").fetchone()[0]
    assert count == 1


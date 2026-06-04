import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE_PATH = PROJECT_ROOT / "data" / "predictions.db"
DATABASE_PATH = Path(os.getenv("MLOPS_DATABASE_PATH", DEFAULT_DATABASE_PATH))


def connect() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_database() -> None:
    with connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS prediction_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                source TEXT NOT NULL,
                latitude REAL,
                longitude REAL,
                features_json TEXT NOT NULL,
                prediction INTEGER NOT NULL,
                prediction_label TEXT NOT NULL,
                precipitation_probability REAL,
                metadata_json TEXT
            )
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_prediction_events_created_at
            ON prediction_events(created_at)
            """
        )


def save_prediction_event(
    features: dict[str, Any],
    prediction: int,
    precipitation_probability: float | None,
    source: str,
    metadata: dict[str, Any] | None = None,
) -> int:
    init_database()
    prediction_label = (
        "precipitation_next_hour" if prediction == 1 else "no_precipitation_next_hour"
    )

    with connect() as connection:
        cursor = connection.execute(
            """
            INSERT INTO prediction_events (
                created_at,
                source,
                latitude,
                longitude,
                features_json,
                prediction,
                prediction_label,
                precipitation_probability,
                metadata_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                source,
                features.get("latitude"),
                features.get("longitude"),
                json.dumps(features),
                prediction,
                prediction_label,
                precipitation_probability,
                json.dumps(metadata) if metadata else None,
            ),
        )
        return int(cursor.lastrowid)


def recent_predictions(limit: int = 20) -> list[dict[str, Any]]:
    init_database()
    safe_limit = max(1, min(limit, 100))

    with connect() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                created_at,
                source,
                latitude,
                longitude,
                features_json,
                prediction,
                prediction_label,
                precipitation_probability,
                metadata_json
            FROM prediction_events
            ORDER BY id DESC
            LIMIT ?
            """,
            (safe_limit,),
        ).fetchall()

    predictions = []
    for row in rows:
        item = dict(row)
        item["features"] = json.loads(item.pop("features_json"))
        metadata_json = item.pop("metadata_json")
        item["metadata"] = json.loads(metadata_json) if metadata_json else None
        predictions.append(item)
    return predictions


def database_health() -> dict[str, Any]:
    init_database()
    with connect() as connection:
        row_count = connection.execute("SELECT COUNT(*) AS count FROM prediction_events").fetchone()

    return {
        "status": "ok",
        "database_path": str(DATABASE_PATH),
        "prediction_events": int(row_count["count"]),
    }

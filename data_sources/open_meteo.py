from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Iterable
from urllib.parse import urlencode
from urllib.request import urlopen

import pandas as pd


ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

WEATHER_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "apparent_temperature",
    "precipitation",
    "rain",
    "pressure_msl",
    "cloud_cover",
    "wind_speed_10m",
    "wind_direction_10m",
]

FEATURE_COLUMNS = ["latitude", "longitude", *WEATHER_VARIABLES]
TARGET_COLUMN = "precipitation_next_hour"


@dataclass(frozen=True)
class Location:
    name: str
    latitude: float
    longitude: float


DEFAULT_LOCATIONS = [
    Location("New York", 40.7128, -74.0060),
    Location("London", 51.5072, -0.1276),
    Location("Bengaluru", 12.9716, 77.5946),
    Location("Tokyo", 35.6762, 139.6503),
    Location("Sydney", -33.8688, 151.2093),
]


def default_training_window(days: int = 365) -> tuple[date, date]:
    end_date = date.today() - timedelta(days=7)
    start_date = end_date - timedelta(days=days)
    return start_date, end_date


def _get_json(url: str, params: dict) -> dict:
    query = urlencode(params)
    request_url = f"{url}?{query}"
    last_error = None

    for attempt in range(1, 4):
        try:
            with urlopen(request_url, timeout=120) as response:
                payload = json.loads(response.read().decode("utf-8"))
            break
        except Exception as exc:
            last_error = exc
            if attempt == 3:
                raise RuntimeError(f"Open-Meteo request failed after {attempt} attempts: {exc}") from exc
            time.sleep(attempt * 2)
    else:
        raise RuntimeError(f"Open-Meteo request failed: {last_error}")

    if "hourly" not in payload:
        reason = payload.get("reason", "Open-Meteo response did not include hourly data.")
        raise RuntimeError(reason)

    return payload


def _hourly_frame(payload: dict, location: Location) -> pd.DataFrame:
    hourly = payload["hourly"]
    frame = pd.DataFrame(hourly)
    missing = [column for column in ["time", *WEATHER_VARIABLES] if column not in frame]
    if missing:
        raise RuntimeError(f"Open-Meteo response is missing columns: {missing}")

    frame["time"] = pd.to_datetime(frame["time"], utc=True)
    frame["latitude"] = location.latitude
    frame["longitude"] = location.longitude
    frame["location_name"] = location.name
    frame = frame.dropna(subset=WEATHER_VARIABLES).reset_index(drop=True)
    return frame


def fetch_historical_weather(
    location: Location,
    start_date: date,
    end_date: date,
) -> pd.DataFrame:
    payload = _get_json(
        ARCHIVE_URL,
        {
            "latitude": location.latitude,
            "longitude": location.longitude,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "hourly": ",".join(WEATHER_VARIABLES),
            "timezone": "UTC",
        },
    )
    return _hourly_frame(payload, location)


def build_labeled_weather_dataset(
    locations: Iterable[Location],
    start_date: date,
    end_date: date,
) -> pd.DataFrame:
    datasets = []

    for location in locations:
        frame = fetch_historical_weather(location, start_date, end_date)
        frame[TARGET_COLUMN] = (frame["precipitation"].shift(-1) > 0).astype(int)
        frame = frame.iloc[:-1].copy()
        datasets.append(frame)

    data = pd.concat(datasets, ignore_index=True)
    return data.dropna(subset=FEATURE_COLUMNS + [TARGET_COLUMN])


def fetch_realtime_weather_row(latitude: float, longitude: float) -> tuple[pd.DataFrame, dict]:
    location = Location("realtime", latitude, longitude)
    payload = _get_json(
        FORECAST_URL,
        {
            "latitude": latitude,
            "longitude": longitude,
            "hourly": ",".join(WEATHER_VARIABLES),
            "forecast_days": 1,
            "forecast_hours": 2,
            "timezone": "UTC",
        },
    )
    frame = _hourly_frame(payload, location)
    if frame.empty:
        raise RuntimeError("Open-Meteo returned no live hourly forecast rows.")

    row = frame.iloc[[0]][FEATURE_COLUMNS].copy()
    metadata = {
        "provider": "open-meteo",
        "source_time": frame.iloc[0]["time"].isoformat(),
        "latitude": latitude,
        "longitude": longitude,
    }
    return row, metadata


def fetch_realtime_weather_rows(locations: Iterable[Location]) -> pd.DataFrame:
    rows = []
    for location in locations:
        row, _ = fetch_realtime_weather_row(location.latitude, location.longitude)
        rows.append(row)
    return pd.concat(rows, ignore_index=True)

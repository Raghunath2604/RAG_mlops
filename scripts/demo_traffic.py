from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from typing import Iterable
from urllib.parse import urlencode
from urllib.request import urlopen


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


def get_json(url: str, timeout: float) -> dict:
    with urlopen(url, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def prediction_url(base_url: str, location: Location) -> str:
    query = urlencode(
        {
            "latitude": location.latitude,
            "longitude": location.longitude,
        }
    )
    return f"{base_url.rstrip('/')}/predict/realtime?{query}"


def generate_demo_traffic(
    base_url: str,
    locations: Iterable[Location] = DEFAULT_LOCATIONS,
    timeout: float = 20.0,
) -> list[dict]:
    results = []
    for location in locations:
        payload = get_json(prediction_url(base_url, location), timeout)
        result = {
            "location": location.name,
            "prediction": payload.get("prediction"),
            "prediction_label": payload.get("prediction_label"),
            "probability": payload.get("precipitation_probability"),
            "database_id": payload.get("database_id"),
        }
        results.append({key: value for key, value in result.items() if value is not None})
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate realtime prediction traffic.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8010")
    parser.add_argument("--timeout", type=float, default=20.0)
    args = parser.parse_args()

    for result in generate_demo_traffic(args.base_url, timeout=args.timeout):
        print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

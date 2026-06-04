from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from typing import Callable
from urllib.request import urlopen


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    detail: str
    required: bool = True


def get_json(url: str, timeout: float) -> dict:
    with urlopen(url, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def get_text(url: str, timeout: float) -> str:
    with urlopen(url, timeout=timeout) as response:
        return response.read().decode("utf-8")


def _check_json(
    name: str,
    url: str,
    timeout: float,
    validator: Callable[[dict], tuple[bool, str]],
    required: bool = True,
) -> CheckResult:
    try:
        payload = get_json(url, timeout)
        ok, detail = validator(payload)
        return CheckResult(name, ok, detail, required=required)
    except Exception as exc:
        return CheckResult(name, False, str(exc), required=required)


def _check_text(
    name: str,
    url: str,
    timeout: float,
    expected: str,
    required: bool = True,
) -> CheckResult:
    try:
        payload = get_text(url, timeout)
        ok = expected in payload
        return CheckResult(name, ok, "ok" if ok else f"missing {expected}", required=required)
    except Exception as exc:
        return CheckResult(name, False, str(exc), required=required)


def run_smoke_tests(
    api_url: str,
    prometheus_url: str,
    grafana_url: str,
    mlflow_url: str | None,
    timeout: float = 20.0,
) -> list[CheckResult]:
    api_url = api_url.rstrip("/")
    prometheus_url = prometheus_url.rstrip("/")
    grafana_url = grafana_url.rstrip("/")

    results = [
        _check_json(
            "api_health",
            f"{api_url}/health",
            timeout,
            lambda payload: (
                payload.get("status") == "ok" and payload.get("model_exists") is True,
                f"status={payload.get('status')} model_exists={payload.get('model_exists')}",
            ),
        ),
        _check_json(
            "api_realtime_prediction",
            f"{api_url}/predict/realtime?latitude=40.7128&longitude=-74.0060",
            timeout,
            lambda payload: (
                "database_id" in payload and "prediction" in payload,
                f"database_id={payload.get('database_id')} prediction={payload.get('prediction')}",
            ),
        ),
        _check_json(
            "api_database",
            f"{api_url}/database/health",
            timeout,
            lambda payload: (
                payload.get("status") == "ok" and payload.get("prediction_events", 0) >= 1,
                f"events={payload.get('prediction_events')}",
            ),
        ),
        _check_json(
            "prometheus_target",
            f"{prometheus_url}/api/v1/query?query=up",
            timeout,
            lambda payload: (
                any(item.get("value", [None, "0"])[1] == "1" for item in payload.get("data", {}).get("result", [])),
                "up query returned a healthy target",
            ),
        ),
        _check_json(
            "grafana_health",
            f"{grafana_url}/api/health",
            timeout,
            lambda payload: (
                payload.get("database") == "ok",
                f"database={payload.get('database')}",
            ),
        ),
    ]

    if mlflow_url:
        mlflow_url = mlflow_url.rstrip("/")
        results.append(
            _check_text(
                "mlflow_ui",
                mlflow_url,
                timeout,
                "<!doctype html",
                required=False,
            )
        )

    return results


def exit_code(results: list[CheckResult]) -> int:
    return 1 if any(result.required and not result.ok for result in results) else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke test the local MLOps stack.")
    parser.add_argument("--api-url", default="http://127.0.0.1:8010")
    parser.add_argument("--prometheus-url", default="http://127.0.0.1:9095")
    parser.add_argument("--grafana-url", default="http://127.0.0.1:3005")
    parser.add_argument("--mlflow-url", default="http://127.0.0.1:5005")
    parser.add_argument("--include-mlflow", action="store_true")
    parser.add_argument("--timeout", type=float, default=20.0)
    args = parser.parse_args()

    results = run_smoke_tests(
        api_url=args.api_url,
        prometheus_url=args.prometheus_url,
        grafana_url=args.grafana_url,
        mlflow_url=args.mlflow_url if args.include_mlflow else None,
        timeout=args.timeout,
    )

    for result in results:
        status = "PASS" if result.ok else "FAIL"
        optional = " optional" if not result.required else ""
        print(f"[{status}] {result.name}{optional}: {result.detail}")

    return exit_code(results)


if __name__ == "__main__":
    raise SystemExit(main())


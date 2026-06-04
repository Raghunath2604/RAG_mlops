# Production Demo Layer Design

## Goal

Make the weather MLOps project look and behave like a polished, demo-ready system: one command starts the stack, one command proves it works, and the monitoring/UI pieces are useful immediately.

## Scope

The upgrade keeps the existing FastAPI, Open-Meteo, SQLite, Prometheus, Grafana, MLflow, drift, and retraining architecture. It adds automation, tests, Grafana provisioning, and clearer documentation around those pieces.

## Architecture

- `api/` remains the inference and persistence surface.
- `scripts/` contains operator/demo commands that can be run against the local stack.
- `monitoring/grafana/` contains provisioning files for datasource and dashboard setup.
- `tests/` contains focused pytest coverage for deterministic logic and demo tooling.
- `.github/workflows/ci-cd.yml` verifies tests, compile checks, Docker config, and import safety.

## Features

- A smoke test verifies API health, realtime prediction, database persistence, Prometheus scrape health, Grafana health, and optionally MLflow.
- A demo traffic generator calls `/predict/realtime` for several global cities so dashboards and database routes populate quickly.
- Grafana automatically provisions the Prometheus datasource and a dashboard for request volume, latency, prediction counts, and API target health.
- CI uses non-network-heavy checks by default and avoids expensive model training as the primary signal.
- README explains the architecture, quick start, demo flow, verification commands, and ports.

## Error Handling

Smoke tests use explicit timeouts, readable failures, and non-zero exit codes. Optional services such as MLflow can be marked optional so the core Docker stack is still testable without them.

## Testing

Pytest covers script URL construction, success/failure behavior, API feature conversion, database persistence, and drift score behavior with temporary files where practical. Live service behavior is covered by `scripts/smoke_test.py`.


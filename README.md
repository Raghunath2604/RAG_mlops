# Real-Time Weather MLOps Project

Production-style MLOps demo using real Open-Meteo weather data, FastAPI inference, SQLite prediction logging, Prometheus metrics, Grafana dashboards, Evidently drift reports, retraining with MLflow tracking, Docker Compose, and automated verification.

## What This Shows

- Real historical weather training data from Open-Meteo
- Real realtime forecast inference through `/predict/realtime`
- SQLite prediction event store at `data/predictions.db`
- Prometheus metrics for requests, latency, errors, and predictions
- Auto-provisioned Grafana datasource and dashboard
- Drift report generation against live prediction traffic
- Retraining trigger with MLflow experiment tracking
- Pytest coverage and one-command smoke testing

## Architecture

```text
Open-Meteo archive      -> model/train.py          -> model/model.pkl
Open-Meteo forecast     -> FastAPI /predict        -> SQLite + logs + metrics
FastAPI /metrics        -> Prometheus              -> Grafana dashboard
data/reference.csv      -> monitoring/drift.py     -> drift_report.html
data/current.csv        -> retraining/trigger.py   -> retraining/retrain.py -> MLflow
```

## Ports

This project uses non-default host ports to avoid conflicts:

- API: http://127.0.0.1:8010
- Frontend: http://127.0.0.1:5173
- Prometheus: http://127.0.0.1:9095
- Grafana: http://127.0.0.1:3005
- MLflow: http://127.0.0.1:5005

## Quick Start

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python model\train.py
docker compose up --build -d
```

Open:

- Frontend dashboard: http://127.0.0.1:5173
- API docs: http://127.0.0.1:8010/docs
- Prometheus: http://127.0.0.1:9095
- Grafana: http://127.0.0.1:3005

Grafana login is the default `admin` / `admin`. The Prometheus datasource and `MLOps Weather Overview` dashboard are provisioned automatically.

## Demo Flow

Open the frontend dashboard:

```text
http://127.0.0.1:5173
```

Generate prediction traffic:

```powershell
.\.venv\Scripts\python scripts\demo_traffic.py
```

Run the full smoke test:

```powershell
.\.venv\Scripts\python scripts\smoke_test.py
```

If MLflow is running too:

```powershell
.\.venv\Scripts\mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db --default-artifact-root mlruns/artifacts --host 127.0.0.1 --port 5005
.\.venv\Scripts\python scripts\smoke_test.py --include-mlflow
```

## API Examples

Realtime weather prediction:

```powershell
curl "http://127.0.0.1:8010/predict/realtime?latitude=40.7128&longitude=-74.0060"
```

Expected response shape:

```json
{
  "database_id": 1,
  "prediction": 0,
  "prediction_label": "no_precipitation_next_hour",
  "precipitation_probability": 0.12,
  "source": {
    "provider": "open-meteo",
    "source_time": "2026-05-14T11:30:00+05:30",
    "latitude": 40.7128,
    "longitude": -74.006
  }
}
```

Other useful endpoints:

```powershell
curl http://127.0.0.1:8010/health
curl http://127.0.0.1:8010/system/status
curl http://127.0.0.1:8010/system/links
curl http://127.0.0.1:8010/mlops/drift/status
curl http://127.0.0.1:8010/features
curl http://127.0.0.1:8010/database/health
curl "http://127.0.0.1:8010/predictions/recent?limit=10"
curl http://127.0.0.1:8010/metrics
```

## Frontend Development

Run the frontend directly:

```powershell
cd frontend
npm install
npm run dev
```

Production build:

```powershell
cd frontend
npm run build
```

## Monitoring

Prometheus queries:

```text
up{job="ml_api"}
mlops_http_requests_total
rate(mlops_http_requests_total[1m])
histogram_quantile(0.95, sum by (le, endpoint) (rate(mlops_http_request_latency_seconds_bucket[5m])))
mlops_predictions_total
mlops_http_errors_total
```

Grafana is provisioned from:

- `monitoring/grafana/provisioning/datasources/prometheus.yml`
- `monitoring/grafana/provisioning/dashboards/dashboards.yml`
- `monitoring/grafana/dashboards/mlops-weather-overview.json`

## Drift and Retraining

Generate live prediction traffic first:

```powershell
.\.venv\Scripts\python scripts\demo_traffic.py
```

Generate an Evidently drift report:

```powershell
.\.venv\Scripts\python monitoring\drift.py
```

Open:

```text
monitoring/reports/drift_report.html
```

Run the drift trigger:

```powershell
.\.venv\Scripts\python retraining\trigger.py
```

When drift exceeds the configured threshold, retraining runs, updates `model/model.pkl`, refreshes `data/reference.csv`, and logs a run to MLflow.

## Testing and Verification

Run local tests:

```powershell
.\.venv\Scripts\python -m pytest -q
```

Compile check:

```powershell
.\.venv\Scripts\python -m compileall api data_sources model monitoring retraining scripts tests
```

Validate Docker Compose:

```powershell
docker compose config --quiet
```

Full local verification:

```powershell
docker compose up --build -d
.\.venv\Scripts\python scripts\demo_traffic.py
.\.venv\Scripts\python scripts\smoke_test.py
cd frontend
npm run build
```

## CI/CD

GitHub Actions runs:

- dependency installation from `requirements-dev.txt`
- Python compile checks
- pytest
- Docker Compose config validation
- Docker image build

Workflow file:

```text
.github/workflows/ci-cd.yml
```

## Stop the Stack

```powershell
docker compose down
```

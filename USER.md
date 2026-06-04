# User Guide: Real-Time Weather MLOps Project

This guide explains how to use the project as a user or evaluator. You do not need to understand every code file first. Follow the steps below to run the system, make predictions, view monitoring dashboards, and test the MLOps workflow.

## What This Project Does

This project predicts whether precipitation is likely in the next hour using real weather data from Open-Meteo.

It includes:

- A prediction API
- A trained ML model
- Realtime weather input
- SQLite prediction history
- Prometheus metrics
- Grafana dashboard
- Drift detection
- Retraining with MLflow tracking
- Smoke tests to confirm the full stack works

## Main URLs

After the project is running, open these in your browser:

```text
API docs:   http://127.0.0.1:8010/docs
Frontend:   http://127.0.0.1:5173
Prometheus: http://127.0.0.1:9095
Grafana:    http://127.0.0.1:3005
Dashboard:  http://127.0.0.1:3005/d/mlops-weather-overview/mlops-weather-overview
MLflow:     http://127.0.0.1:5005
```

Grafana login:

```text
Username: admin
Password: admin
```

## Start the Project

Open PowerShell in the project folder:

```powershell
cd c:\Users\raghu\Downloads\project1_int\mlops-project
```

Start the Docker stack:

```powershell
docker compose up -d
```

If you need to rebuild the API image:

```powershell
docker compose up --build -d
```

Check that the containers are running:

```powershell
docker compose ps
```

You should see these services running:

- `mlops_project_frontend`
- `mlops_project_api`
- `mlops_project_prometheus`
- `mlops_project_grafana`

Open the main frontend dashboard:

```text
http://127.0.0.1:5173
```

## Start MLflow

MLflow is not part of Docker Compose in this project. Start it separately:

```powershell
.\.venv\Scripts\mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db --default-artifact-root mlruns/artifacts --host 127.0.0.1 --port 5005
```

Then open:

```text
http://127.0.0.1:5005
```

## Check Everything Is Working

Run the smoke test:

```powershell
.\.venv\Scripts\python scripts\smoke_test.py --include-mlflow
```

Expected result:

```text
[PASS] api_health
[PASS] api_realtime_prediction
[PASS] api_database
[PASS] prometheus_target
[PASS] grafana_health
[PASS] mlflow_ui optional
```

If all checks pass, the full project is working.

## Make a Realtime Prediction

The easiest way is from the frontend dashboard:

1. Open `http://127.0.0.1:5173`
2. Enter latitude and longitude
3. Click `Predict`

You can also call the API directly.

Use the API endpoint:

```powershell
curl "http://127.0.0.1:8010/predict/realtime?latitude=40.7128&longitude=-74.0060"
```

Example response:

```json
{
  "database_id": 1,
  "prediction": 0,
  "prediction_label": "no_precipitation_next_hour",
  "precipitation_probability": 0.25,
  "source": {
    "provider": "open-meteo",
    "source_time": "2026-05-14T11:30:00+05:30",
    "latitude": 40.7128,
    "longitude": -74.006
  }
}
```

Meaning:

- `prediction: 0` means no precipitation predicted
- `prediction: 1` means precipitation predicted
- `precipitation_probability` is the model's estimated probability
- `database_id` confirms the prediction was saved

## Generate Demo Traffic

Run this command to create predictions for several cities:

```powershell
.\.venv\Scripts\python scripts\demo_traffic.py
```

This sends realtime prediction requests for cities such as New York, London, Bengaluru, Tokyo, and Sydney.

Use this before opening Grafana so the dashboard has data to show.

## View Recent Predictions

Open this in your browser:

```text
http://127.0.0.1:8010/predictions/recent?limit=10
```

Or use PowerShell:

```powershell
curl "http://127.0.0.1:8010/predictions/recent?limit=10"
```

This shows predictions stored in SQLite.

## View the API Documentation

Open:

```text
http://127.0.0.1:8010/docs
```

You can test API endpoints directly from this page.

Important endpoints:

- `GET /health`
- `GET /features`
- `POST /predict`
- `GET /predict/realtime`
- `GET /predictions/recent`
- `GET /database/health`
- `GET /metrics`

## View Monitoring in Grafana

Open:

```text
http://127.0.0.1:3005/d/mlops-weather-overview/mlops-weather-overview
```

The dashboard shows:

- API target health
- Request rate
- API latency
- Prediction counts
- API errors

If the dashboard looks empty, run:

```powershell
.\.venv\Scripts\python scripts\demo_traffic.py
```

Then refresh Grafana.

## View Raw Metrics in Prometheus

Open:

```text
http://127.0.0.1:9095
```

Useful queries:

```text
up{job="ml_api"}
mlops_http_requests_total
mlops_predictions_total
mlops_http_errors_total
rate(mlops_http_requests_total[1m])
```

## Run Drift Detection

First generate some prediction traffic:

```powershell
.\.venv\Scripts\python scripts\demo_traffic.py
```

Then generate the drift report:

```powershell
.\.venv\Scripts\python monitoring\drift.py
```

The report is saved here:

```text
monitoring/reports/drift_report.html
```

Open that file in your browser to inspect the drift report.

## Run Retraining

Run:

```powershell
.\.venv\Scripts\python retraining\trigger.py
```

If drift is detected, the project retrains the model and saves a new model file:

```text
model/model.pkl
```

Retraining runs are logged in MLflow:

```text
http://127.0.0.1:5005
```

## Run Tests

Run:

```powershell
.\.venv\Scripts\python -m pytest -q
```

Expected result:

```text
9 passed
```

## Stop the Project

Stop Docker services:

```powershell
docker compose down
```

If MLflow was started in a separate terminal, stop it by pressing:

```text
Ctrl + C
```

## Common Problems

### Docker build fails with Docker Hub timeout

This can happen if Docker Hub is slow or the network is unstable. Try:

```powershell
docker compose up -d
```

If the image already exists locally, this starts the project without rebuilding.

### Grafana asks for login

Use:

```text
admin / admin
```

Grafana may ask you to change the password. You can skip or change it.

### Dashboard has no data

Generate traffic:

```powershell
.\.venv\Scripts\python scripts\demo_traffic.py
```

Then refresh the dashboard.

### MLflow is not opening

Start it manually:

```powershell
.\.venv\Scripts\mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db --default-artifact-root mlruns/artifacts --host 127.0.0.1 --port 5005
```

### API prediction fails

Check:

```powershell
docker compose ps
curl http://127.0.0.1:8010/health
```

The API needs the trained model at:

```text
model/model.pkl
```

## Best Demo Order

Use this order when showing the project:

1. Start Docker:

```powershell
docker compose up -d
```

2. Start MLflow:

```powershell
.\.venv\Scripts\mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db --default-artifact-root mlruns/artifacts --host 127.0.0.1 --port 5005
```

3. Run smoke test:

```powershell
.\.venv\Scripts\python scripts\smoke_test.py --include-mlflow
```

4. Generate demo traffic:

```powershell
.\.venv\Scripts\python scripts\demo_traffic.py
```

5. Open API docs:

```text
http://127.0.0.1:5173
```

6. Open API docs:

```text
http://127.0.0.1:8010/docs
```

7. Open Grafana dashboard:

```text
http://127.0.0.1:3005/d/mlops-weather-overview/mlops-weather-overview
```

8. Open MLflow:

```text
http://127.0.0.1:5005
```

9. Run drift and retraining:

```powershell
.\.venv\Scripts\python monitoring\drift.py
.\.venv\Scripts\python retraining\trigger.py
```

This shows the complete MLOps story: prediction, logging, monitoring, drift, retraining, and experiment tracking.

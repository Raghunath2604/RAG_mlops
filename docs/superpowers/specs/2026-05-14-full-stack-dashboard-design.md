# Full Stack Dashboard Design

## Goal

Turn the working MLOps backend into a complete portfolio-ready application with a polished frontend dashboard, backend dashboard endpoints, and a simple run flow.

## Product

The app is a real-time weather MLOps cockpit. A user can open one frontend, inspect system health, make realtime precipitation predictions, review stored prediction events, and jump to Grafana, Prometheus, MLflow, and API docs.

## Architecture

- `api/app.py` remains the FastAPI backend and gains dashboard-friendly endpoints.
- `frontend/` is a React + Vite app.
- The frontend calls FastAPI directly through a small API client.
- Docker Compose runs API, Prometheus, Grafana, and optionally the frontend.
- MLflow remains a separate local process because the existing project already stores MLflow runs locally.

## Backend Additions

- CORS middleware for local frontend development.
- `GET /system/status`: combines API/model/database/link health into one dashboard payload.
- `GET /system/links`: returns important service URLs.
- `POST /demo/traffic`: generates realtime prediction traffic for default demo locations.
- `GET /mlops/drift/status`: reports whether reference/current/drift report artifacts exist.

## Frontend Experience

The first screen is the working dashboard, not a marketing page. It uses a quiet, operational style with dense but readable panels:

- System status strip
- Realtime prediction form
- Prediction result panel
- Recent predictions table
- MLOps artifact status
- Service link buttons for API docs, Grafana, Prometheus, MLflow
- Demo traffic action

## Error Handling

Frontend requests show loading, success, and error states. Backend endpoints return structured JSON and keep existing prediction errors as HTTP errors.

## Testing

Backend tests cover new routes. Frontend uses a production build as the verification gate. Full live verification uses the existing smoke test plus direct frontend dev server access.


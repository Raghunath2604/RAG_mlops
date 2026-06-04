# Production Demo Layer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a production-demo layer that makes the MLOps stack testable, observable, and easy to demonstrate.

**Architecture:** Keep the existing service code stable and add small focused modules around it: pytest tests, operator scripts, Grafana provisioning, CI checks, and README updates. The new scripts use only the Python standard library so they work in the existing virtual environment and CI.

**Tech Stack:** Python, pytest, FastAPI TestClient, Docker Compose, Prometheus, Grafana provisioning, MLflow.

---

### Task 1: Test Baseline and Demo Script Contracts

**Files:**
- Create: `requirements-dev.txt`
- Create: `tests/test_api_core.py`
- Create: `tests/test_database.py`
- Create: `tests/test_demo_scripts.py`
- Create: `tests/test_drift_trigger.py`

- [ ] Write tests for API feature conversion and prediction response shape.
- [ ] Write tests for SQLite prediction persistence using a temporary database.
- [ ] Write failing tests for `scripts.demo_traffic` and `scripts.smoke_test`.
- [ ] Write drift trigger tests using temporary CSV files.
- [ ] Run focused pytest commands and confirm new script tests fail before implementation.

### Task 2: Demo and Smoke Scripts

**Files:**
- Create: `scripts/__init__.py`
- Create: `scripts/demo_traffic.py`
- Create: `scripts/smoke_test.py`

- [ ] Implement demo traffic generation for a small list of global cities.
- [ ] Implement smoke test checks for API, prediction, DB, Prometheus, Grafana, and optional MLflow.
- [ ] Run focused tests and make them pass.

### Task 3: Grafana Provisioning

**Files:**
- Create: `monitoring/grafana/provisioning/datasources/prometheus.yml`
- Create: `monitoring/grafana/provisioning/dashboards/dashboards.yml`
- Create: `monitoring/grafana/dashboards/mlops-weather-overview.json`
- Modify: `docker-compose.yml`

- [ ] Add the Prometheus datasource at `http://prometheus:9090`.
- [ ] Add a dashboard with API request, latency, prediction, and scrape health panels.
- [ ] Mount provisioning files into the Grafana container.
- [ ] Validate Docker Compose config.

### Task 4: CI and Documentation

**Files:**
- Modify: `.github/workflows/ci-cd.yml`
- Modify: `README.md`

- [ ] Add pytest and compile checks to CI.
- [ ] Keep Docker build validation.
- [ ] Document quick start, demo flow, monitoring, MLflow, tests, and smoke checks.

### Task 5: Verification

**Files:**
- No code changes expected.

- [ ] Run `python -m compileall api data_sources model monitoring retraining scripts tests`.
- [ ] Run `python -m pytest -q`.
- [ ] Run `docker compose config --quiet`.
- [ ] Recreate the Docker stack.
- [ ] Run `python scripts/smoke_test.py --include-mlflow`.
- [ ] Report exact verified URLs and commands.


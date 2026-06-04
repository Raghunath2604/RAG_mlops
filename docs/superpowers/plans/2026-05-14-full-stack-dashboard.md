# Full Stack Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a React dashboard on top of the existing FastAPI MLOps backend.

**Architecture:** Add small dashboard-specific FastAPI endpoints, then create a Vite React frontend that calls those endpoints. Keep the existing MLOps services intact and expose them through dashboard links.

**Tech Stack:** FastAPI, pytest, React, Vite, TypeScript, CSS, Docker Compose.

---

### Task 1: Backend Dashboard API

**Files:**
- Modify: `api/app.py`
- Test: `tests/test_dashboard_api.py`

- [ ] Add failing tests for `/system/links`, `/system/status`, `/mlops/drift/status`, and `/demo/traffic`.
- [ ] Add CORS middleware.
- [ ] Implement the endpoints with existing database, model, and Open-Meteo helpers.
- [ ] Run pytest and confirm backend tests pass.

### Task 2: Frontend App

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/api.ts`
- Create: `frontend/src/styles.css`
- Create: `frontend/tsconfig.json`
- Create: `frontend/vite.config.ts`

- [ ] Create Vite React app files.
- [ ] Build API client for dashboard endpoints.
- [ ] Build dashboard UI with prediction form, status cards, recent predictions, artifact status, and service links.
- [ ] Run frontend build.

### Task 3: Integration and Docs

**Files:**
- Modify: `docker-compose.yml`
- Modify: `README.md`
- Modify: `USER.md`

- [ ] Add frontend service to Docker Compose.
- [ ] Document frontend run commands and URL.
- [ ] Run final project verification.


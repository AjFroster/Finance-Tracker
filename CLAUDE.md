# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Goal

Build a personal finance desktop app that keeps Google Sheets as the source of truth while surfacing data through a proper database-backed UI. The user edits data in Google Sheets; everything downstream is read-only.

Architecture: `Google Sheets → GitHub Actions cron → AWS RDS PostgreSQL → FastAPI → nginx frontend`

See `sheets-to-app-architecture.html` for the interactive architecture diagram.

## Planned Stack

| Layer | Tech |
|---|---|
| Sync job | Python, `gspread`, GitHub Actions scheduled workflow |
| Database | AWS RDS PostgreSQL (free-tier `db.t3.micro`, Postgres 15) |
| Backend | FastAPI, SQLAlchemy (async), Alembic migrations |
| Frontend | Plain HTML/CSS/JS, served by nginx |
| Runtime | Docker Compose (FastAPI + nginx containers) |
| Secrets | GitHub Secrets for CI; Docker env vars for the app |

## Intended Project Structure

```
sync/
  sync_sheets.py        # reads Sheets, upserts to RDS
  requirements.txt
backend/
  app/
    main.py             # FastAPI app, CORS config
    models.py           # SQLAlchemy models
    database.py         # engine + session factory
  alembic/              # migrations
  requirements.txt
  Dockerfile
frontend/
  index.html
  nginx.conf
  Dockerfile
docker-compose.yml
.github/workflows/
  sync.yml              # cron + workflow_dispatch trigger
```

## Key Commands (once code exists)

```bash
# Run the full stack locally
docker compose up --build

# Run only the backend (for dev)
cd backend && uvicorn app.main:app --reload

# Run database migrations
docker compose exec backend alembic upgrade head

# Trigger sync manually (local)
cd sync && python sync_sheets.py

# Run backend tests
cd backend && pytest
```

## Critical Architecture Notes

**GitHub Actions → RDS connectivity**: GitHub Actions uses dynamic/ephemeral IPs — you cannot whitelist a static IP in the RDS security group. Options: whitelist [GitHub's published IP ranges](https://api.github.com/meta) (changes over time), or run the sync from a self-hosted runner with a known IP.

**Secrets wiring**: `GOOGLE_CREDENTIALS` (service account JSON) and `DATABASE_URL` are GitHub Secrets consumed by the sync workflow. `DATABASE_URL` is also injected into the FastAPI container as a Docker env var — same secret name, two injection points.

**CORS**: FastAPI must allow requests from the frontend origin. In Docker Compose, nginx proxies the frontend's API calls to FastAPI, so the origin will be the same host — configure `CORSMiddleware` to allow the frontend's served domain/port.

**Alembic migrations**: Run `alembic upgrade head` before the app serves traffic. Wire this into the FastAPI container entrypoint or as a Docker Compose `depends_on` + init step.

**Frontend is v1 read-only**: No write path from the UI back to the database. All edits go through Google Sheets → sync job.

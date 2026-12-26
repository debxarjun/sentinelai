# SentinelAI

SentinelAI is an industrial predictive-maintenance platform for simulated and future IoT-connected machine fleets. It pairs a Next.js dashboard with a FastAPI service, PostgreSQL, real-time updates, anomaly detection, and an auditable AI maintenance copilot.

## Phase 1 status

This repository contains the foundational architecture, database/API design, Docker Compose environment, and a runnable FastAPI service. Subsequent phases add authentication, simulation, ML, dashboard modules, and RAG.

## Run locally

1. Copy `.env.example` to `.env` and set strong secrets.
2. Run `docker compose up --build`.
3. Open `http://localhost:8000/docs` for the API.

The health endpoint is available at `GET http://localhost:8000/api/v1/health`.

## Deployment

The Next.js dashboard is deployed from the `frontend` directory on Vercel. Set
`NEXT_PUBLIC_API_URL` in Vercel to the public backend URL with its `/api/v1` suffix. The FastAPI,
PostgreSQL, simulator, and ML services require a Docker-capable backend host such as Render,
Railway, Fly.io, or a cloud VM; they cannot run as a persistent Docker Compose stack on Vercel.
Update the backend `CORS_ORIGINS` to the resulting Vercel URL before production use.

`render.yaml` defines a no-cost demo backend. Render's free web service sleeps after 15 minutes of
inactivity and has ephemeral files; its free PostgreSQL expires after 30 days. Upgrade those services
before using the hosted demo for durable data or continuous operations.

## Phase 2 API workflow

On first startup, migrations run and create the roles plus a development administrator. Change
`BOOTSTRAP_ADMIN_PASSWORD` in `.env` before any non-local use.

1. Use `POST /api/v1/auth/token` with the configured administrator email as `username` and its
   password to obtain a bearer token.
2. Authorize in `/docs`, then create machines through `POST /api/v1/machines`.
3. Add clearly labelled simulator telemetry through `POST /api/v1/machines/{machine_id}/telemetry`.
4. All signed-in roles can retrieve machines and telemetry; only administrators and maintenance
   managers can create machines or telemetry.

## Phase 3 simulation

The application seeds six machines and begins writing readings labelled `source: simulator` every
five seconds. The profiles cover normal operation, rising temperature, excess vibration, pressure
instability, RPM variation, and simultaneous anomalies. Inspect `GET /api/v1/simulation/status`
in `/docs` after authorizing. Live subscribers can use `ws://localhost:8000/ws/dashboard` for all
readings or `ws://localhost:8000/ws/machines/{machine_id}` for a single machine. Both require the
access token as a `?token=` query parameter.

## Phase 4 machine learning

The prediction service begins untrained. Place a compatible, licensed AI4I-style CSV in `datasets/`,
rebuild the backend, and call `POST /api/v1/ml/train` as an administrator with its filename. The API
stores the model plus reproducible dataset fingerprint and evaluation metrics in `trained_models/`.
Use `GET /api/v1/ml/models/latest` to confirm its state. The prediction endpoint returns a failure
probability and random-forest tree-spread uncertainty; neither is a guaranteed failure or remaining
useful-life estimate.

## Phase 5 anomaly detection and alerts

After at least 20 normal M-001 readings exist, call `POST /api/v1/anomaly-detector/train` as an
administrator. The Isolation Forest then evaluates every incoming simulator reading across
temperature, vibration, pressure, and RPM. Detected anomalies are persisted and are available from
`GET /api/v1/anomalies`. Alerts are created at most once per active machine condition and can be
reviewed with `GET /api/v1/alerts`.

## Documentation

- `docs/architecture.md` — system architecture and module boundaries
- `docs/database-schema.md` — PostgreSQL data model
- `docs/api-design.md` — API surface and conventions
- `docs/ml-pipeline.md` — model training and serving design
- `docs/roadmap.md` — phased implementation plan


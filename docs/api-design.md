# API Design

All endpoints are namespaced under `/api/v1`, return JSON, validate Pydantic contracts, and use ISO-8601 UTC timestamps. Collection endpoints use `limit`, `cursor`, and explicit filters. Mutations are protected by JWT and role checks.

| Area | Endpoints |
| --- | --- |
| System | `GET /health` |
| Authentication | `POST /auth/register`, `POST /auth/token`, `GET /auth/me` |
| Dashboard | `GET /dashboard/summary`, `GET /dashboard/trends` |
| Machines | `GET,POST /machines`, `GET,PATCH /machines/{machine_id}`, `GET /machines/{machine_id}/telemetry` |
| Predictions | `GET /machines/{machine_id}/predictions`, `POST /predictions/evaluate` |
| Anomalies and alerts | `GET /anomalies`, `GET,PATCH /alerts/{alert_id}` |
| Maintenance | `GET,POST /maintenance/tasks`, `PATCH /maintenance/tasks/{task_id}`, `POST /maintenance/tasks/{task_id}/approve` |
| Copilot | `POST /copilot/sessions`, `POST /copilot/sessions/{session_id}/messages` |
| Reports | `POST /reports`, `GET /reports/{report_id}/download` |
| Real-time | `WS /ws/machines/{machine_id}`, `WS /ws/dashboard` |

Error responses follow `{ "detail": "human readable message", "code": "MACHINE_NOT_FOUND" }`. The generated OpenAPI contract at `/docs` is the authoritative field-level documentation.

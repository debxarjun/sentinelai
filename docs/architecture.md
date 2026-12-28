# System Architecture

```text
Next.js 16 dashboard -- REST/WebSocket --> FastAPI application --> PostgreSQL
       |                                      |       |
       |                                      |       +-- Vector store (RAG)
       |                                      +-- ML model registry
       |                                      +-- Sensor simulator / future MQTT adapter
       |                                      +-- Background jobs and alert rules
       +-- Browser authentication (JWT) ------+
```

## Services and boundaries

- **Frontend**: presentation, client cache, charting, authentication state, and WebSocket subscriptions. It never owns telemetry truth or model decisions.
- **API**: validates commands, enforces role access, exposes query endpoints, and owns transactions.
- **Simulation/ingestion**: emits labeled simulated readings through the same service interface intended for a future MQTT adapter.
- **ML service**: persists versioned artifacts and evaluation metadata; prediction outputs remain probability estimates rather than guaranteed failures or RUL.
- **Anomaly service**: scores recent multi-sensor windows with Isolation Forest and debounces continuous events before alert creation.
- **RAG service**: retrieves documents and relevant maintenance records, then cites source class in every response.

## Reliability principles

Telemetry writes are append-only. State-changing maintenance actions require authenticated users and, when auto-suggested, an explicit human approval. Alert deduplication uses a machine, condition, and active-window key. Simulated readings are marked at ingestion and remain marked through reports and assistant responses.

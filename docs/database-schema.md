# Database Schema

All primary keys are UUIDs. All mutable tables have `created_at` and `updated_at` timestamps in UTC; append-only event tables have `recorded_at` or `occurred_at`.

| Entity | Key fields | Relationships / indexes |
| --- | --- | --- |
| `users` | email, password_hash, is_active | unique email; many-to-many roles |
| `roles` | name | predefined administrator, maintenance_manager, technician, viewer |
| `user_roles` | user_id, role_id | composite primary key |
| `machines` | machine_code, name, type, status, location, simulated | unique machine_code; indexed status/location |
| `sensor_readings` | machine_id, temperature_c, vibration_mm_s, pressure_bar, rpm, operating_state, source | index `(machine_id, recorded_at DESC)` and source |
| `predictions` | machine_id, model_version, failure_probability, uncertainty, feature_snapshot | index `(machine_id, generated_at DESC)` |
| `anomalies` | machine_id, detector_version, score, severity, status, signal_snapshot | index machine/status and occurred_at |
| `alerts` | machine_id, anomaly_id, category, dedupe_key, status, recommended_action | unique active dedupe key enforced by service; index status/created_at |
| `maintenance_tasks` | machine_id, title, priority, status, assignee_id, scheduled_for, requires_approval | index machine/status/scheduled_for |
| `maintenance_history` | machine_id, task_id, technician_id, work_performed, downtime_minutes | index machine/completed_at |
| `documents` | title, source_type, checksum, storage_uri, embedding_status | unique checksum |
| `document_chunks` | document_id, content, embedding, metadata | vector index when pgvector is enabled |
| `chat_sessions` | user_id, title | index user/updated_at |
| `chat_messages` | session_id, role, content, citations | index session/created_at |

Alembic migrations create and evolve the schema; `Base.metadata.create_all` is reserved for local bootstrap only.

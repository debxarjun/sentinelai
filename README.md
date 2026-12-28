# SentinelAI

SentinelAI is a predictive-maintenance demo for a simulated industrial fleet. It combines a FastAPI and PostgreSQL backend with a Next.js command-center dashboard. The demo streams simulated sensor readings, estimates failure risk from process measurements, detects unusual telemetry, and raises reviewable alerts.

## Five-phase status

| Phase | Status | What is included |
| --- | --- | --- |
| 1. Foundation | Complete | FastAPI, PostgreSQL, migrations, Docker Compose, configuration, and health endpoint. |
| 2. Identity and APIs | Complete | Bearer-token login, role-aware machine and telemetry APIs, and seeded demo assets. |
| 3. Live simulation | Complete | Six simulated machines, periodic sensor readings, status endpoint, and WebSocket telemetry. |
| 4. Failure prediction | Complete | Bundled UCI AI4I 2020 dataset, automatically trained Random Forest, model report, prediction API, and dashboard risk form. |
| 5. Anomaly detection and alerts | Complete | Isolation Forest trained from the M-001 baseline, automatic scoring of incoming telemetry, persisted anomalies, and an alert queue in the dashboard. |

The fleet and AI4I training data are explicitly simulated. The failure score is a model estimate for demonstration and decision support; it is not a guaranteed failure prediction or remaining-useful-life estimate.

## Run locally

1. Copy `.env.example` to `.env` and set a strong `JWT_SECRET_KEY`, database password, and `BOOTSTRAP_ADMIN_PASSWORD`.
2. From the repository root, run `docker compose up --build`.
3. Open the dashboard at `http://localhost:3000` and the API docs at `http://localhost:8000/docs`.

The backend health check is `GET http://localhost:8000/api/v1/health`. The app seeds six simulated machines. The admin email and password are controlled by `BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD` in `.env`.

On startup, the backend trains the Phase 4 model from the bundled dataset if the model is missing or the dataset changed. Phase 5 trains after at least 20 simulator readings from M-001 are available. Models are saved to `TRAINED_MODELS_DIRECTORY`.

## Phase 2: sign-in and API workflow

1. In Swagger at `/docs`, authorize with the configured admin email and password. The token endpoint is `POST /api/v1/auth/token`.
2. Create and inspect assets with `POST /api/v1/machines` and `GET /api/v1/machines`.
3. Submit readings with `POST /api/v1/machines/{machine_id}/telemetry` or let the simulator populate readings.
4. Read telemetry with `GET /api/v1/machines/{machine_id}/telemetry`.

The seeded administrator can create machines and readings. Keep the generated or configured credentials private, and replace the password before sharing a deployment.

## Phase 3: simulator and live telemetry

The simulator writes a reading for each of six demo machines every five seconds. Its profiles include normal operation and changing temperature, vibration, pressure, and RPM. All generated data is marked as simulator data.

- Status: `GET /api/v1/simulation/status`
- Fleet stream: `ws://localhost:8000/ws/dashboard?token=<access-token>`
- One machine stream: `ws://localhost:8000/ws/machines/{machine_id}?token=<access-token>`

The dashboard's Overview, Machine Monitoring, and Live Intelligence screens display fleet status, charts, and recent readings.

## Phase 4: failure risk

The backend bundles `datasets/ai4i2020.csv`, the [UCI AI4I 2020 Predictive Maintenance Dataset](https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset). The dataset has 10,000 synthetic records and is distributed under CC BY 4.0 with attribution. Citation: Matzka, S. (2020), [DOI 10.24432/C5HS5C](https://doi.org/10.24432/C5HS5C). See `datasets/README.md` for attribution.

At startup, the backend fits a Random Forest on air temperature, process temperature, rotational speed, torque, and tool wear. It saves an evaluation report and dataset fingerprint with the model. The dashboard's **Failure Risk** screen accepts these five measurements and displays a failure probability and tree-spread uncertainty.

- Model state and evaluation report: `GET /api/v1/ml/models/latest`
- Estimate: `POST /api/v1/ml/predict`
- Optional administrator retraining: `POST /api/v1/ml/train`

The API prediction includes a note that the result is an estimate, not a guarantee or useful-life calculation. For reproducibility, the report includes the dataset SHA-256 and evaluation metrics.

## Phase 5: anomaly detection and alerts

The Isolation Forest uses four telemetry fields: temperature, vibration, pressure, and RPM. It learns a baseline from the first 20 M-001 readings, then scores new simulator readings. Detected anomalies are stored and can create one active alert per machine condition. The dashboard's **Alerts** screen shows detector state and open alerts.

- Detector state: `GET /api/v1/anomaly-detector/status`
- Anomalies: `GET /api/v1/anomalies`
- Open alerts: `GET /api/v1/alerts?status=open`
- Optional administrator retraining: `POST /api/v1/anomaly-detector/train`

The simulator starts only after app startup. On a fresh database, wait about two minutes for 20 M-001 samples; detector training then happens automatically. If the detector flags a later reading, the alert queue updates on its next refresh.

## Deployment

The Next.js dashboard is deployed on Vercel. Set `NEXT_PUBLIC_API_URL` to the public backend URL followed by `/api/v1`. The `render.yaml` blueprint defines the Docker API and PostgreSQL services. Its Docker build context includes the repository root so the backend image can access the bundled dataset.

The configured Render free service sleeps after inactivity and has ephemeral model files; the backend rebuilds missing models at startup. The free PostgreSQL database is temporary and expires under Render's free-tier retention limits. Use persistent paid services before relying on this demo for durable data or continuous operations. Set the backend CORS origin to the Vercel site before using the hosted dashboard.

## Project references

- `docs/architecture.md` — services and boundaries
- `docs/database-schema.md` — PostgreSQL schema
- `docs/api-design.md` — API surface
- `docs/ml-pipeline.md` — prediction and model-serving design
- `docs/roadmap.md` — longer-term work beyond the five phases above


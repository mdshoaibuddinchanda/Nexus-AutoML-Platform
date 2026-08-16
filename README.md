# Nexus AutoML Platform

Nexus is a secure, full-stack AutoML workspace for uploading tabular CSV data,
profiling immutable dataset versions, running reproducible classification
experiments, and downloading traceable model/metrics artifacts. It is designed
as a portfolio-quality production baseline: the API and worker are separated,
the browser is a typed React application, and every tenant-scoped resource is
authorized on the server.

See [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) for the precise boundary
between implemented code and external launch work.

## What is implemented

- FastAPI REST API with Argon2 password hashing, short-lived JWT sessions,
  HttpOnly browser cookies, bearer-token support for automation, and explicit
  admin authorization (there is no prompt/header-based privilege escalation).
- Workspace → project → dataset → immutable version ownership boundaries.
- CSV upload limits, filename sanitization, SHA-256 content-addressed storage,
  schema/quality profiling, target validation, and safe artifact downloads.
- Celery/Redis worker execution with deterministic seeds, preprocessing for
  numeric/categorical columns, stratified cross-validation, metrics, timelines,
  optional MLflow mirroring when the deployment explicitly installs an audited
  MLflow release, and joblib/JSON artifacts.
- A server-backed catalog of 12 supported classifiers, so the API and UI share
  one model capability definition rather than maintaining separate lists.
- React + TypeScript + React Query frontend with a conventional dashboard,
  responsive navigation, real API state, upload/profile screens, experiment
  controls, polling timelines, charts, cancellation, privacy settings, session
  timeout warnings, dark mode, and artifact downloads.
- Alembic migration entry point, Docker Compose services, Caddy automatic HTTPS,
  security headers, CI, linting, type checks, dependency auditing, and tests.

The current supported experiment family is supervised **classification**. CSV
is the only upload format by design; adding arbitrary files without a malware
scanning and sandboxing policy would be unsafe.

### Supported model matrix

The catalog currently exposes 12 classifiers: Logistic Regression, Random
Forest, Extra Trees, Gradient Boosting, Decision Tree, AdaBoost, Support Vector
Classifier, K-Nearest Neighbors, Gaussian Naive Bayes, Multilayer Perceptron,
LightGBM, and XGBoost. Every one is exercised by a mixed numeric/categorical
fit-and-predict smoke test in `tests/test_worker.py`; the UI reads the list from
`GET /api/v1/models` rather than maintaining a second hardcoded list.

## Architecture

```text
Browser (React/Vite) ── HTTPS/Caddy ── FastAPI ── PostgreSQL
                                      │       └── Redis ── Celery worker
                                      └── private persistent volume
```

`backend/routers` contains the API surface, `backend/dependencies.py` contains
reusable ownership checks, `backend/worker.py` is the execution boundary, and
`frontend/src` contains the application shell and pages. The browser never
receives filesystem paths or database credentials.

## Local development

Requirements: Python 3.12, Node 22+, and `uv` (or pip).

```powershell
uv venv
uv pip install --python .venv -r requirements-dev.txt
npm --prefix frontend ci
python scripts/seed_demo.py
```

Start the API and Vite frontend in two terminals, or use the Windows helper:

```powershell
uv run uvicorn backend.main:app --reload --port 8000
npm --prefix frontend run dev
# or: .\scripts\start_demo.bat
```

Open `http://localhost:5173`. The Vite proxy sends `/api/*` to port 8000.
The demo seeder creates a local Iris CSV and a user; set
`NEXUS_DEMO_PASSWORD` to choose the demo password. Demo mode uses eager Celery
execution and SQLite. It must not be used as a public deployment.

## Production deployment with HTTPS

1. Copy `.env.example` to `.env` and replace every placeholder with secrets
   from a secret manager. Never commit `.env`.
2. Point `DOMAIN` to the server's public DNS record and allow TCP 80/443.
3. Run `docker compose build` and `docker compose up -d`.
4. Caddy obtains and renews the certificate automatically for `DOMAIN`; the
   API is not exposed directly to the Internet.
5. Verify `/health/live`, `/health/ready`, login, upload, and an experiment
   before announcing the service.

For a one-host, low-volume site, use `docker-compose.small.yml` with
`.env.small`. It keeps SQLite and one Celery worker on the host and avoids the
PostgreSQL service. Do not use that profile for concurrent or high-volume
traffic; switching to the full Compose profile is the upgrade path.

PostgreSQL and Redis are persistent services. Dataset/artifact files are on a
private Docker volume; use encrypted disks and scheduled backups in a real
deployment. For multi-node deployments, replace the local volume with a
private object store and add malware scanning, retention, and key management.

## Security controls

- Production refuses the development JWT secret and wildcard CORS.
- HTTPS/HSTS is enforced at Caddy and security headers are emitted by both
  proxy and API; API docs are disabled in production.
- Browser credentials use an HttpOnly, SameSite cookie; scripts cannot read the
  session token. Sessions expire after 30 minutes, show a renewal warning, and
  can be renewed without exposing a token. Native/API clients may send the
  bearer token explicitly.
- Passwords use Argon2; request schemas reject unknown fields and constrain
  usernames, targets, algorithms, and upload sizes.
- Every dataset, experiment, timeline, and artifact query joins through the
  authenticated workspace owner. IDs alone never grant access.
- Upload paths are content-addressed and downloads are confined to the artifact
  directory. Server paths, model URIs, secrets, and database fields are not
  returned to the browser.
- No user-provided prompt is interpreted as an instruction, and no endpoint
  accepts an admin role from request data. Keep admin-only routes private and
  require a separate audited identity provider before adding them.

## Quality commands

```powershell
uv run ruff check .
uv run ruff format --check .
uv run python -m pytest
npm --prefix frontend run typecheck
npm --prefix frontend run lint
npm --prefix frontend run build
npm --prefix frontend audit --audit-level=high
```

`scripts/qa_runner.bat` runs the same checks on Windows. CI runs backend and
frontend checks on every push and pull request, with an aggregate quality gate
that blocks a green workflow unless both suites pass.

## Deliberate next-stage work

This repository is now a deployable, secure baseline, but a real SaaS launch
still requires operational ownership outside source code: domain/DNS and cloud
accounts, secret-manager wiring, encrypted backups and restore drills, alerting
and error tracking, malware scanning for uploads, privacy/retention policy,
load testing, a managed MLflow/object store, and an audited admin/SSO workflow.
Those are external controls; claiming they are provisioned by a local checkout
would be misleading.

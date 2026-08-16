# Project status

Updated 2026-08-16. This file distinguishes shipped code from design notes so
the repository is not mistaken for a completed SaaS operation.

## Completed in the current baseline

| Area | Status | Evidence |
| --- | --- | --- |
| API and persistence | Complete baseline | FastAPI routers, SQLAlchemy 2 models, Alembic entry point |
| Authentication | Complete baseline | Argon2, JWT, HttpOnly cookie, bearer automation support, logout, browser-session renewal |
| Tenant isolation | Complete baseline | Workspace-owner joins on datasets, experiments, timelines, artifacts |
| Dataset flow | Complete baseline | CSV-only upload, size limit, sanitized names, SHA-256, profiling, versions |
| ML execution | Complete baseline | Celery task, preprocessing, deterministic target-label encoding, stratified CV, 12 classifier choices, metrics |
| Artifact flow | Complete baseline | Model/metrics files, hashes, owner-scoped downloads, path containment |
| Frontend | Complete baseline | Conventional dashboard with light/dark themes, React/TypeScript pages, React Query, responsive shell, polling, charts, privacy/session settings |
| Deployment | Ready to configure | Docker Compose, PostgreSQL, Redis, Caddy automatic HTTPS, Nginx SPA |
| Quality gates | Passing locally | 30 tests, 86.6% measured backend coverage, Ruff, mypy, Bandit, pip-audit, npm audit |

## What is intentionally not claimed as finished

- A public URL, DNS record, cloud account, certificate issuance, secret manager,
  backups, monitoring, and alerting require an actual deployment account.
- S3/GCS storage is an extension point; the baseline uses a private local/Docker
  volume. Production object storage needs malware scanning, retention, and key
  management decisions.
- Classification is implemented. Regression, time-series, explainability,
  statistical significance testing, hyperparameter search, and a model registry
  are not yet implemented as user-facing features.
- MLflow is optional because the base dependency audit must remain clean; install
  and audit a chosen MLflow release before enabling it.
- There is no audited SSO/admin console, billing, team invitations, or formal
  privacy/retention workflow.

For the stated small audience, `docker-compose.small.yml` is the practical
deployment profile: one host, SQLite, one worker, Redis, and Caddy HTTPS. The
full Compose profile remains available if the project later needs concurrent
traffic or managed PostgreSQL.

## Directory guide

Keep these directories as the active product:

- `backend/`: API, auth, ownership checks, persistence, worker.
- `frontend/src/`: current web application. `src/pages/` contains screens;
  `src/components/AppShell.tsx` is the shared shell.
- `tests/`: API, tenant isolation, upload, worker, and artifact tests.
- `deploy/`, `Dockerfile.*`, `docker-compose.yml`: deployment assets.
- `alembic/`, `scripts/`, `.github/`: migrations, local/QA helpers, CI.

`docs/adr/` records accepted, deferred, and proposed decisions. Generated local
database files are not product code and are intentionally left untouched when
they may contain user data.

# Changelog

## 2.0.0 — 2026-08-16

- Rebuilt the API around typed SQLAlchemy models, ownership checks, secure
  sessions, dataset versions, experiment timelines, and artifact downloads.
- Replaced the demo frontend with a typed React application backed by real API
  state and live experiment polling.
- Added Celery execution, deterministic preprocessing, cross-validation, and a
  verified 12-model classifier matrix.
- Normalized arbitrary CSV class labels at the worker boundary so XGBoost and
  the other classifiers share the same string-label behavior; class order is
  retained in the metrics artifact.
- Added Docker/Caddy deployment profiles, CI, dependency audits, and local
  quality documentation.
- Added a small single-host profile for the intended temporary low-volume site.
- Replaced the dark, decorative visual treatment with a restrained light
  dashboard and added account/privacy controls plus browser session renewal and
  timeout warnings.

# ADR 002: Celery workflow boundary

**Status:** Accepted

The API creates an experiment and queues one Celery task. The worker owns
validation, preprocessing, stratified cross-validation, model selection, and
artifact creation. SQLAlchemy is the source of truth for experiment state and
`TaskLog` rows; the UI polls those rows for progress.

The small deployment runs one worker. A later scale-out can increase worker
count without changing the API contract.

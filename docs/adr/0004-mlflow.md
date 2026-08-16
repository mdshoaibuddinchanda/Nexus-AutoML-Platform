# ADR 004: Optional MLflow mirror

**Status:** Deferred / optional

The relational database and stored artifact hashes remain the source of truth.
The worker has an isolated best-effort MLflow mirror hook, but MLflow is not in
the base dependency set because every deployed dependency must pass the
security audit. A deployment may install and audit a chosen MLflow release
before enabling the mirror.

# ADR 006: Universal Artifact Storage

**Context:** The platform generates Models, SHAP plots, PDFs, and Logs. These must be stored and versioned securely.

**Decision:**
1. **Database Schema:** Create an `Artifact` table storing `id, type, uri, hash, version, experiment_id, run_id, fold_id, pipeline_id`.
2. **Storage Abstraction:** Implement a `StorageBackend` interface. We will launch with `LocalStorage`, but the system is designed to inject `S3Storage` or `GCSStorage` instantly via dependency inversion.

**Consequences:** Perfect traceability of generated files and zero code refactoring required when scaling to cloud storage.

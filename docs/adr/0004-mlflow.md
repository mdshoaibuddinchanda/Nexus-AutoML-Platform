# ADR 004: MLflow as an Artifact Mirror

**Context:** We need a way to track experiments, parameters, and models.

**Decision:** MLflow will be used strictly as an **artifact and metrics mirror**, not the source of truth. The relational Database remains the absolute source of truth. MLflow receives data via the Event Bus.
Additionally, we will utilize MLflow's arbitrary tagging to log: `Feature Schema, Dataset Hash, Feature Hash, Git Branch, Docker Image Digest, OS, CUDA Version`.

**Consequences:** We gain MLflow's UI and model registry capabilities without tightly coupling our business logic to its specific storage limitations.

# ADR 002: Workflow Engine & Policies

**Context:** The execution layer must be observable, recoverable, and decoupled from the actual tasks.

**Decision:** We are implementing an Event-Driven Workflow Engine.
1. **Event Bus:** Tasks do not write to the database directly. They emit events (e.g., `TaskFinishedEvent`). Subscribers (MLflow, Timeline, Notification) listen to these events.
2. **TaskLog:** A central table recording exact states, durations, hardware usage, and artifacts.
3. **Policies:** Tasks are governed by explicit `RetryPolicy` (Never, Immediate, Exponential, Manual) and Data Contracts (validation fails = no training).

**Consequences:** The system becomes extensible. Adding a new notification system simply means adding a new subscriber to the Event Bus, rather than rewriting the Celery tasks.

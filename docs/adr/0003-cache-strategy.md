# ADR 003: Dataset identity and caching

**Status:** Deferred

Dataset uploads use SHA-256 content hashes and immutable dataset versions. A
feature-cache table is intentionally not exposed until cache invalidation,
software-version keys, and eviction policy are implemented and tested.

This keeps the current product deterministic without claiming a cache that does
not yet exist.

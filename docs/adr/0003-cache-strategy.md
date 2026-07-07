# ADR 003: BLAKE3 & Parquet Cache Strategy

**Context:** Machine learning workflows rerun frequently. Recomputing feature engineering or SHAP values is expensive.

**Decision:**
1. **Hashing Algorithm:** Use BLAKE3. It is significantly faster than SHA-256 and MD5, which is critical when hashing large metadata structures.
2. **Cache Key Composition:** `Dataset Version + Feature Engineering Version + Pipeline Version + Hyperparameters + Random Seed + Software Version`. This strict composition ensures that *any* change in logic or environment busts the cache.
3. **Storage Format:** Use Apache Parquet. It is columnar, compressed, and language-agnostic, making it vastly superior to pickled NumPy arrays.

**Consequences:** Near-instant resumption of identical pipelines without stale cache bugs.

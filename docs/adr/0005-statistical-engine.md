# ADR 005: Abstract Statistical Engine

**Context:** We need to evaluate if one algorithm is statistically significantly better than another.

**Decision:** Implement a `BaseStatisticalTest` abstraction. The engine will execute a `StatisticalPipeline` (e.g., `Test -> Correction -> Effect Size -> Visualization`). 

**Consequences:** Hardcoded Wilcoxon/Friedman logic is avoided. Future researchers can seamlessly inject Bayesian tests, Permutation tests, or Bootstrap methods without altering the core pipeline.

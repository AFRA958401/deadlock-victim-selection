# Q1-targeted simulator corrections (working copy only)

This is a separate, non-destructive working copy. It does not replace the original repository, historical datasets, or manuscript.

## Corrections implemented

1. **Runtime contention signal:** the previous estimator's pressure input was mean requested units per waiting job. In the supplied workload this was effectively constant because requests were one unit. The revised estimator uses the maximum per-resource waiting demand divided by that resource type's instance capacity, combined with the blocked fraction in the existing EWMA.
2. **Bounded-policy termination cost:** the victim score now includes the configured termination penalty when a `path-a-bounded` selection would reach the lifetime victimisation cap. Previously, the cost function only considered `max_victimisations`, which can be unset for this policy.
3. **Competing-risk completion latency:** terminated jobs are no longer treated as ordinary right-censored observations for the completion-time percentile. Aalen–Johansen cumulative incidence is used for successful completion with termination as a competing event; the 99th percentile is returned as `None` if the successful-completion cumulative incidence does not reach 0.99. The legacy Kaplan–Meier helper remains for compatibility but is not used for the new endpoint.
4. **High-priority denominator:** high-priority outcome counts and rates are now calculated only over jobs that arrived within the simulation horizon; the output reports the arrived denominator.

## Validation

- Python compilation passed.
- 26 unit tests passed, including five new tests for the corrections.
- These tests validate implementation behavior, not research claims or Q1 readiness.

## Required before any confirmatory run

- Review the revised metric definitions with the supervisor/statistician.
- Freeze the policy definitions, endpoints, workload-family split, and statistical analysis plan before looking at held-out results.
- Use a fresh output directory and publish the exact source hashes/environment.
- Do not mix these new outputs with the historical 4,050 / 1,890 / 810 datasets.
- Implement faithful comparator algorithms and a real-engine integration before claiming production relevance.

## Scope limitation

The bounded policy proves only a per-process maximum number of victim selections under the implemented termination rule. It does not prove starvation freedom, completion for every process, or general progress in real systems.

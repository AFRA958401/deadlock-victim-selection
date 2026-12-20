# Path A status — exploratory prototype

## Exact scope of the cap
The simulator limits **regular** victim selections per process/epoch to `victim_cap` (default 3). With epoch rollover disabled (the default), regular selections are also lifetime-bounded, assuming counters are initialized and preserved. If every candidate in a detected cycle has reached the cap:
- `path_a_emergency_override=True` (default) permits an emergency victim; it is separately recorded and **not covered by the regular cap**.
- If override is disabled, selector returns `None` and the unresolved cycle is counted.
- Legacy epoch rollover is retained only for compatibility and must not be used in confirmatory runs.

This design separates bounded regular selection from emergency progress fallback. An emergency rollback may break the current detected cycle if the victim's held resources are released. It does not prove starvation freedom, eventual completion, or bounded total victimizations. Repeated emergency victimization is possible and must be measured.

## Implemented and tested
- Candidate score and cap eligibility.
- Explicit emergency fallback and disable switch.
- Emergency selections counted separately; no hidden automatic termination after five victimizations.
- Runtime contention EWMA prototype.
- Tests for cap, emergency behavior, disabled fallback, and estimator arithmetic.

## Not completed
- Formal progress proof under the simulator's resource-release and restart assumptions.
- Runtime contention estimator validation.
- Train/validation/test tuning of weights or cap.
- Confirmatory experiments, full statistics, ablation/sensitivity.
- Real database/system validation.

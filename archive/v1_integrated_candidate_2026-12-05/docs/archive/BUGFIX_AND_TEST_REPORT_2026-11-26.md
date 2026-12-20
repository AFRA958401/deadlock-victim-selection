# Bugfix and test report — 2026-11-26

## Changes
- Wait-for graph uses allocated holders, including running jobs, and emits edges from waiting jobs to blockers.
- Cycle length validation and ring request generation are tested for configured cycle lengths.
- Timeout detection uses explicit `None` handling, including wait start at simulation time 0.
- Path A default changed to lifetime cap with rollover disabled; when all candidates are capped it returns no victim. Optional rollover remains available only as an explicitly weaker per-epoch experimental mode.
- Oracle uses the full job list and static resource-capacity input in the simulator. This is still a simplified synthetic oracle; its fidelity is not established.
- Censored latency output includes unfinished arrivals as horizon-arrival lower-bound values; survival-analysis methods are still not implemented.

## Tests
`python -m unittest test_path_a_extension.py test_extended_simulator.py -v` — 16 tests passed in the updated package environment (2026-11-27). Tests cover configuration, ring graph detection, holder edges, timeout at zero, deterministic runs, smoke outputs, and epoch rollover.

## Smoke run
`python run_expanded_experiments.py --smoke --out epoch_smoke.csv` completed 60 rows across 6 configurations. The 60-row smoke run was rerun twice and output files matched byte-for-byte. Smoke run only; not confirmatory, no inferential claims.

## Limitations
No real DB engine, faithful prevention-policy baselines, training/validation/test tuning, confirmatory statistical analysis, survival analysis, or Q1-ready performance evidence is present. Default Path A lifetime cap may leave deadlocks unresolved; optional rollover is only a per-epoch cap and is not a starvation-freedom proof. The oracle is a simulator-level approximation and requires validation.

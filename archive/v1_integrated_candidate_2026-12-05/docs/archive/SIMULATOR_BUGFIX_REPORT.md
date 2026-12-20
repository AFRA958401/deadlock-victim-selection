# Simulator Bugfix Report (2026-11-26)

## Fixed in the current experimental branch
1. **Wait-for graph holder omission:** detection now constructs the graph from all jobs, so running jobs holding resources are included; only waiting jobs are graph vertices requesting resources.
2. **Cycle-length parameter:** workload generation now validates `2 <= cycle_length <= n_resources` and creates a ring-request pattern for configured cycle lengths. The expanded smoke configuration uses cycle length 3 with 3 resource types. The full grid excludes invalid cycle/resource combinations.
3. **Timeout at timestamp zero:** timeout detection checks `wait_started is not None`, so a wait that began at simulation time 0 is not treated as missing.
4. **Oracle graph input:** the small-case oracle now sees all current holders rather than waiting jobs only.
5. **Latency censoring:** jobs that were terminated are counted among non-completed jobs and included with horizon-based censored latency; high-priority unfinished includes terminated jobs.

## Verification
- `python -m pytest -q`: **13 passed** in the current environment.
- `python -m py_compile extended_simulator.py run_expanded_experiments.py`: passed.
- Fixed smoke run: **60 rows** (10 policies × 3 detection modes × 2 seeds), output `expanded_smoke_fixed.csv`.

## Limitations / not fixed by this patch
- The simulator is still an abstract synthetic model; its resource accounting, arrivals, restart behavior, and deadlock structure require model validation.
- Configured ring request patterns do not guarantee that every batch forms an actual deadlock under asynchronous arrivals and service timing.
- Oracle is exact only for its modeled graph and small candidate sets; it is not a real-system oracle.
- The smoke run is not confirmatory evidence. It does not demonstrate a 10% improvement or Q1 readiness.
- Real database integration, faithful prevention baselines, tuning/test split, full grid, ablation, sensitivity, and publication-level statistics remain outstanding.

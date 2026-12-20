# Supervisor checklist status — 2026-11-27

## Newly completed in this package revision
- Added a distinct `path-a-bounded` policy. It enforces a **lifetime** cap C by excluding processes with C victimizations and terminating/releasing a process on its C-th victimization. This is an explicit abort/termination trade-off, not a free fairness guarantee.
- Added an induction proof for the per-process lifetime bound and a conditional finite-cycle argument with assumptions and limitations (`FORMAL_PATH_A_BOUNDED_TERMINATION.md`).
- Added `high_priority_terminated` to outcomes so priority harm from the bounded-termination policy is visible.
- Added the bounded policy to the 72-cluster sensitivity experiment and reran 3,024 synthetic runs (72 workload configurations × 3 seeds × 14 policies).
- Added a single-command regeneration script: `python reproduce_sensitivity_all.py`. It creates raw runs, paired cluster-bootstrap contrasts, and a policy summary CSV.
- Verified 34/34 unit tests, Python compilation, and the new sensitivity run.

## Updated exploratory results (72 clusters, 3 seeds, 14 policies)
Mean outcomes from this synthetic run:
- `path-a-bounded`: wasted work 127.14; throughput 0.10873; mean terminated processes/run 2.15; maximum observed victimizations/process 3.
- `wait-die-proxy`: wasted work 121.57; throughput 0.11235; mean terminated processes/run 0; maximum observed victimizations/process 4.
- `minimum-cost`: wasted work 130.17; throughput 0.10506; mean terminated processes/run 0.
- `adaptive-runtime`: wasted work 135.05; throughput 0.10795; mean terminated processes/run 0.

The lower wasted-work result for `path-a-bounded` must be interpreted alongside its mean 2.15 terminated processes per run. It does not establish a superior practical policy. `wait-die-proxy` remains a heuristic proxy, not a faithful wait-die implementation. All results are synthetic and exploratory; cluster count is 72 but only 3 seeds per cluster.

## Still not completed / cannot be truthfully claimed
1. Real PostgreSQL/InnoDB integration of the victim-selection policy remains pending; the PostgreSQL 16 engine harness was executed and validates database deadlock detection and rollback/commit only.
2. TPC-C and skewed key-value workloads on a real engine.
3. Faithful wound-wait, wait-die, SQL Server, InnoDB, and prior-[5] implementations.
4. Full factorial coverage of simultaneous independent deadlocks and resource instances 4; the current simulator is not an engine-faithful concurrency benchmark.
5. A preregistered confirmatory study with supervisor-frozen primary endpoint, minimum important effect, power analysis, and untouched holdout.
6. A general starvation-freedom theorem. The new proof covers a per-process lifetime victimization bound and a conditional fixed-cycle argument only; termination can harm high-priority and ordinary processes.
7. Full manuscript merge, one-third literature review reduction, page-one contribution rewrite, results/abstract/conclusion consistency, and DOI/reference verification.

**Verdict: NOT Q1 SUBMISSION READY.** The PostgreSQL 16 engine validation was executed successfully, but custom-policy integration and real database performance evaluation remain incomplete. No real database policy-performance claims are made.

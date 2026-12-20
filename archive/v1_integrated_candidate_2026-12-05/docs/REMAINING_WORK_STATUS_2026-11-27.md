# Remaining-work status (2026-11-27)

## Verified in this environment
- 29/29 unit tests pass (`python -m unittest discover -v`).
- Smoke run: 60 output rows; output matches `expanded_smoke_current.csv` byte-for-byte.
- Python compilation succeeds for repository scripts and PostgreSQL harness scripts.
- Path A cap invariant checker/proof is limited to regular selections with rollover disabled; no starvation/progress theorem is claimed.
- Added repeated PostgreSQL engine-validation harness (`postgres_integration/repeated_deadlock_benchmark.py`) for 100 repetitions, requiring one SQLSTATE 40P01, one committed transaction, and expected final state per round.

## Not run / not established
- PostgreSQL/Docker is unavailable in this authoring environment; the repeated DB harness is compile-checked only and has not been executed.
- No implementation of the proposed victim-selection policy inside PostgreSQL or another production DBMS.
- Simulation baselines are not faithful engine implementations.
- No preregistered confirmatory benchmark, workload-clustered power analysis, or external reproduction.
- No formal starvation-freedom/eventual-resolution proof.
- Final manuscript merge and bibliography/DOI verification remain outstanding.

## Interpretation
This package is a research prototype and reproducible simulation package. It is not represented as Q1-submission-ready or as validated in a real DB engine. The newly added PostgreSQL harness tests only engine deadlock detection/rollback behavior, not the research policy.

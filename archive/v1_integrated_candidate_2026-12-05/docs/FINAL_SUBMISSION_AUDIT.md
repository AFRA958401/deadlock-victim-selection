# Final submission audit — 2026-11-27 (updated)

**Verdict: NOT READY for Q1 journal submission.**

## Verified in this workspace
- 34 unit tests pass on current repository state.
- Custom-weight tuning experiment and train/validation/test splits exist; exploratory split test did not show an advantage over simpler policies.
- Historical intermediate sensitivity experiment: 72 synthetic workload clusters × 3 seeds × 13 policies = 2,808 runs. This was superseded by the latest 14-policy, 3,024-run dataset.
- Path A emergency fallback is separately tracked; a strict-cap policy is available to expose the tradeoff. Strict mode may report unresolved cycles.
- The Docker-based PostgreSQL 16 engine harness was executed successfully: SQLSTATE 40P01, transaction rollback/commit behaviour, expected final state, and a repeated 100-round benchmark were verified. The custom victim-selection policy has not been integrated.

## Outstanding critical blockers
1. No formal progress/starvation-freedom proof. The cap is an invariant for regular victim selections when epoch rollover is disabled. Emergency selections are outside the cap. Strict-cap mode can leave a detected cycle unresolved.
2. Synthetic results are exploratory, not preregistered/confirmatory, and do not demonstrate robust superiority over adaptive-runtime/fixed-weight.
3. The custom policy is not integrated into PostgreSQL or another real engine; the executed harness demonstrates PostgreSQL engine deadlock detection and transaction rollback/commit only.
4. Baselines are proxies/inspired heuristics, not faithful implementations of SQL Server/InnoDB, wound-wait/wait-die, or prior work.
5. Small-case oracle is not a general oracle; identical output to minimum-cost in the new grid calls for auditing its utility and cycle-breaking coverage.
6. A Kaplan–Meier p99 estimator is now implemented and returns null when the percentile is not identifiable. For the latest path-a-bounded policy, p99 was estimable in only 16.2% of runs; no broad p99 inference is justified. The legacy censoring proxy remains descriptive only.
7. Full manuscript merge, result consistency across Abstract/Methods/Results/Discussion/Conclusion, figure/source checks, DOI/reference audit remain outstanding.
8. No external validation of claims, benchmark dataset, real DB workloads (TPC-C or skewed key-value), instrumentation overhead, CPU, or latency distribution.

## Recommendation
Do not submit or claim Q1 readiness. Next priority: audit the simulator/oracle model, freeze endpoints and workload-family split, run a separate confirmatory synthetic study only after corrections, then implement and execute an engine integration/benchmark. Align the manuscript only to evidence that is actually produced.

## Latest update
See `ADDITIONAL_FIXES_2026-11-27.md` for the historical intermediate 2,808-run experiment, KM survival quantile handling, proxy comparators, and limitations. The latest extended dataset contains 3,024 runs. The verdict remains NOT READY.

## Additional bounded-cap revision (2026-11-27)
- Added `path-a-bounded`, which enforces a lifetime victimization cap by terminating and releasing a process on its C-th victimization. Formal induction proof and conditional fixed-cycle argument: `FORMAL_PATH_A_BOUNDED_TERMINATION.md`.
- Added a termination outcome for high-priority jobs and a reproducible sensitivity command (`python reproduce_sensitivity_all.py`).
- New sensitivity run: 72 clusters × 3 seeds × 14 policies = 3,024 runs. `path-a-bounded` mean wasted work 127.14, throughput 0.10873, but terminates an average 2.15 processes/run, including approximately 0.64 high-priority processes/run. Its Kaplan-Meier p99 was estimable in only 16.2% of runs. `wait-die-proxy` has lower mean wasted work 121.57 and higher throughput 0.11235; it remains a non-faithful heuristic proxy.
- 34/34 unit tests pass; Python compilation and checksums pass.
- This does not remove the critical real-engine, faithful-baseline, confirmatory-study, and manuscript blockers. Verdict remains NOT READY for Q1 submission.

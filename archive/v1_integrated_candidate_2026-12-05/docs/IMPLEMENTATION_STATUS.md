# Implementation status — 27 Nov 2026

**Completed in this package:** legacy artifacts preserved; simulator targeted fixes; Path A regular-cap with separately tracked emergency fallback; no hidden victim-termination default; custom weight policy; train/validation/test workload split by configuration; 56-vector weight grid search; exploratory held-out synthetic results; paired comparison helper and Holm correction; manuscript positioning corrected to label Path A exploratory; executed PostgreSQL 16 engine deadlock validation harness; updated tests and checksums.

**Verification after latest checklist update:** 34 unit tests pass. Two new 60-row smoke outputs are byte-identical. Python compilation passes. Split experiment was run: selected weights (0, 0.8, 0, 0.2) performed worse than simple cost baselines on the held-out synthetic split.

**Still incomplete:** formal progress/starvation guarantee; confirmatory, adequately powered workload-clustered study; cluster-aware statistics; ablation; faithful baselines; real PostgreSQL/InnoDB policy integration and benchmarks; estimable survival p99 for most workloads; complete manuscript merge; DOI/bibliographic audit.

Synthetic results are exploratory. The project is **not ready for journal/Q1 submission**. The Path A emergency selections are outside the regular victim cap; the bound applies only to regular selections and does not guarantee progress.

## Update 2026-11-27
- Added `path-a-strict`, which disables emergency overrides; unresolved deadlock checks are reported and this is not claimed as progress-guaranteeing.
- Historical initial sensitivity grid: 72 condition clusters, 3 seeds each, 11 policies, 2,376 runs; superseded by later expanded datasets. Results: `sensitivity_results.csv`; cluster-bootstrap statistics: `cluster_bootstrap_stats.csv`; narrative: `NEW_SENSITIVITY_RESULTS_2026-11-27.md`.
- Executed the PostgreSQL 16 engine validation harness (`postgres_integration/`), confirming database deadlock detection and rollback/commit behaviour. The custom victim-selection policy is not integrated into PostgreSQL.
- Current repository unit tests: 34 pass; smoke output regenerated and repeat is byte-identical.
- Submission status remains NOT READY; see updated final audit.

## Additional checklist update — 27 Nov 2026
- Added right-censoring-aware Kaplan–Meier p99; null is reported when the quantile is not identifiable. The older percentile proxy remains descriptive only.
- Added wound-wait-style and wait-die-style proxy comparators to the sensitivity grid; these are not faithful algorithm implementations.
- Historical intermediate sensitivity run: 72 clusters × 3 seeds × 13 policies = 2,808 runs; superseded by the latest 3,024-run, 14-policy dataset. See `sensitivity_results_updated.csv`, `cluster_bootstrap_stats_updated.csv`, and `ADDITIONAL_FIXES_2026-11-27.md`.
- KM p99 was estimable in only 29.6%–43.1% of runs. This is insufficient for broad p99 claims.
- Latest test count: 34 passing. The project remains NOT READY for Q1 submission.

## 2026-11-27 bounded-lifetime update
A separate `path-a-bounded` variant now enforces a true lifetime cap C by terminating a process at its C-th victimization and releasing its resources. This creates an explicit abort/termination trade-off. The proof is in `FORMAL_PATH_A_BOUNDED_TERMINATION.md`; it is not a general starvation-freedom proof. The policy is included in `run_clustered_sensitivity.py`. See `FINAL_CHECKLIST_STATUS_2026-11-27.md` for the latest results and remaining external validation requirements.





## Latest 14-policy bounded Path A sensitivity dataset
The extended dataset contains 3,024 synthetic runs across 72 workload clusters, 3 seeds, and 14 policies (216 runs per policy). For `path-a-bounded`, mean wasted work was 127.14, throughput 0.10873, mean terminated processes 2.15/run, and mean high-priority terminations approximately 0.64/run. Maximum observed victimizations per process was 3. Kaplan-Meier p99 was estimable in only 16.2% of runs. Results are exploratory and do not establish general superiority or real database performance.

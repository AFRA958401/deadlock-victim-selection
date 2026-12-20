# Deadlock victim-selection research package

This is a research-development package, **not a journal-ready submission**. It preserves the original manuscript, legacy results, and earlier experiments. New code/results are clearly separated.

## Tracks
- **Legacy study:** original four-factor adaptive score and historic outputs; do not mix its results with Path A.
- **Extension:** `path_a_extension.py` plus `extended_simulator.py`, synthetic only. Path A has a configured cap on *regular* victim selections. If all candidates are capped, an optional emergency fallback may choose a capped candidate; emergency selections are counted separately and are not covered by the regular-selection bound. This fallback can break a detected cycle only if rollback releases the blocking allocation; it does not prove starvation freedom or eventual completion.

## Reproducibility and current tests
```bash
python -m unittest discover -v
python run_expanded_experiments.py --smoke --out expanded_smoke_current.csv
python run_expanded_experiments.py --smoke --out expanded_smoke_repeat.csv
cmp expanded_smoke_current.csv expanded_smoke_repeat.csv
```
Current smoke output is `expanded_smoke_current.csv` (60 rows). The latest independent rerun was byte-identical. Earlier smoke CSVs are archived and must not be used as current evidence.

A workload-split exploratory weight-tuning experiment is available in `tune_and_test_weights.py`. It searches training workload families, reports validation, and evaluates a held-out synthetic test split. Results are **not confirmatory**.

A further sensitivity grid is available (includes explicitly labelled wound-wait-style and wait-die-style proxies; not faithful prevention implementations):
```bash
python run_clustered_sensitivity.py --seeds 3 --horizon 200 --jobs 30 --boot 2000 --out sensitivity_results.csv --stats cluster_bootstrap_stats.csv
```
Historical experiment versions: the initial 11-policy dataset contains 2,376 runs, and the intermediate 13-policy dataset contains 2,808 runs. The latest extended dataset contains 3,024 runs across 72 workload clusters, 3 seeds, and 14 policies. Its files are `sensitivity_bounded_patha_2026-11-27.csv` and `policy_summary_sensitivity_bounded_patha_2026-11-27.csv`. Interpret all results as exploratory, not as an independent confirmatory study. The latest results and caveats are in `docs/FINAL_CHECKLIST_STATUS_2026-11-27.md` and `docs/FINAL_SUBMISSION_AUDIT.md`. The older sensitivity report is retained as historical documentation.

Path A strict-cap mode (`path-a-strict`) disables emergency overrides. It may leave cycles unresolved; the emergency-enabled `path-a` can exceed the regular cap via separately marked emergency victimizations. Neither variant has a starvation-freedom proof.

`paired_analysis.py` provides paired bootstrap CIs, paired sign-flip tests, and Holm adjustment utilities. These utilities do not replace a preregistered analysis plan and have not yet been applied to a confirmatory study.

## PostgreSQL integration harness
`postgres_integration/` now contains a Compose file and concurrent SQL/Python deadlock-detection check. The Docker-based PostgreSQL 16 harness was executed successfully in our validation environment. A single deadlock test and repeated 100-round benchmark verified SQLSTATE 40P01, transaction rollback/commit behavior, and expected final database state. This validates engine deadlock detection and recovery only; it does not integrate or evaluate our custom victim-selection policy. 

## Current limits
- Synthetic model only; no PostgreSQL/InnoDB policy patch, TPC-C, or skewed key-value validation.
- Wound-wait, wait-die, reference [5], and vendor policies are proxies/inspired rules, not faithful reproductions.
- Small-case oracle is an exact one-victim cycle-breaker search only when it can find a single victim that removes all cycles and candidate count is <=10; otherwise it falls back to minimum-cost heuristic.
- Train/validation/test tuning and a sensitivity grid exist, but they are exploratory. No preregistered confirmatory study, complete ablation, independent reproduction, or publication-grade statistical claims.
- Results are exploratory. Do not claim Q1 readiness, production superiority, or a 10% gain.

## Main documents
See `docs/ADDITIONAL_FIXES_2026-11-27.md`, `docs/FINAL_SUBMISSION_AUDIT.md`, `docs/IMPLEMENTATION_STATUS.md`, `docs/PATH_A_EXPERIMENTAL_STATUS.md`, and `docs/EXPANDED_EXPERIMENT_PROTOCOL.md`.


## Additional bounded-termination variant (2026-11-27)
`path-a-bounded` is a separate simulator policy with a hard lifetime cap: a process is eligible only while its total victimization count is below `victim_cap`; on its cap-th victimization it is terminated and releases its resources. Therefore, within this simulator, each process is victimized at most C times. This is a bounded-abort trade-off, not starvation freedom for surviving jobs and not a database-engine implementation. It may sacrifice a process to make progress. The older `path-a` and `path-a-strict` policies retain their distinct emergency/strict semantics.

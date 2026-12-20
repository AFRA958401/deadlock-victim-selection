# Research continuation: work completed and honest remaining blockers (27 Nov 2026)

## New work completed in this revision

1. Added `tune_and_test_weights.py`, which uses a workload-family split rather than splitting repeated run rows. It searches a 56-vector simplex grid on training workload configurations, evaluates the selected vector on validation configurations, and then reports it on an unseen test workload split. The selection objective is mean wasted work, with throughput used only as a deterministic tie-breaker.
2. Added a separate test-set comparison report with paired run-level bootstrap intervals and sign-flip tests plus Holm adjustment across the six predeclared comparisons. These are exploratory only: four held-out workload configurations and five seeds per configuration are too few workload clusters for confirmatory/general claims; the current analysis does not cluster uncertainty by workload family.
3. Results: selected weights `(cost=0.00, history=0.80, priority=0.00, remaining-work=0.20)`. The selected score was worse on training/validation/test than several simpler rules. Test-set mean wasted work: tuned-weight 136.70; fixed-weight 127.10; adaptive-runtime 127.60; Path A 128.05; minimum-cost 110.70; InnoDB-inspired 110.70; small-case-oracle 110.70. Throughput means: 0.0925; 0.0955; 0.0955; 0.0953; 0.0982; 0.0982; 0.0982 respectively. These synthetic test data do not support a performance claim for the tuned score or Path A.
4. Paired test comparisons (positive would mean tuned score reduces wasted work; negative means it is worse): versus fixed weight -9.60 (95% CI -17.90 to -1.15; raw p=.044; Holm p=.132); adaptive runtime -9.10 (CI -17.80 to -0.20; p=.0665; Holm=.133); Path A -8.65 (CI -16.95 to -0.10; p=.0682; Holm=.133); minimum-cost -26.00 (CI -34.70 to -17.45; p=.0001; Holm=.0006); InnoDB-inspired -26.00 (same); small-case-oracle -26.00 (same). Pair-level CIs/tests are exploratory and are not adjusted for workload-cluster dependence.
5. Updated the replacement Introduction/Literature Review positioning: the completed manuscript is now the earlier adaptive four-factor simulator study; Path A is explicitly a separate exploratory extension and not a validated contribution. This reduces the mismatch with the legacy Methods/Results/Conclusion, but a full manuscript merge and section-by-section review is still required.
6. Re-ran `python -m unittest discover -v`: 29 tests passed. Re-ran the 60-row smoke runner; output matched the archived current smoke CSV byte-for-byte.

## Explicit limits

- This is synthetic simulation, not a PostgreSQL/InnoDB integration or TPC-C/skewed key-value test. No PostgreSQL server, Docker executable, or psycopg driver was available in this environment, so a real engine could not be run. The database-specific baselines are inspired heuristics, not faithful engine implementations.
- The weight-split experiment is exploratory. It does not constitute preregistration or a confirmatory experiment. It demonstrates that tuning is implemented, but the tuned policy did not improve the held-out synthetic results.
- The regular Path A count is capped per process over the simulation when rollover is disabled. Emergency selections are separately recorded and outside that cap; therefore there is no bound on total selections if emergency fallback remains enabled. This is a selection-count invariant only, not a progress, starvation-freedom, or completion theorem.
- The latency metric remains a censoring proxy, not a Kaplan-Meier p99. Do not claim p99 completion latency from it.
- DOI and author/year metadata have not been independently audited against publisher records.

## Next required work for journal-level claims

1. Workload-clustered design with substantially more held-out workload families; freeze endpoints and comparison family before execution.
2. Confirmatory reruns with paired seeds, cluster-aware uncertainty, effect sizes, multiplicity, sensitivity and ablation.
3. Faithful baselines or clearly scoped proxy labels; never present timestamp-based transaction prevention as post-detection OS victim-selection.
4. Real-system testbed with engine/version/config, benchmark, instrumentation and policy integration; only then discuss external validity.
5. Merge manuscript, remove unsupported extension claims, reconcile tables/figures/data and verify every bibliography item/DOI.

**Verdict remains NOT READY for Q1/journal submission.**

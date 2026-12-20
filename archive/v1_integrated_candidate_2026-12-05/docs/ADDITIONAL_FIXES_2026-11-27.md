> Historical note: This document describes the intermediate 13-policy, 2,808-run experiment. It is superseded by the latest 14-policy, 3,024-run dataset.

# Additional checklist work — 2026-11-27

## Implemented in this update
- Added a Kaplan–Meier estimator for right-censored completion-time quantiles. The simulator now emits `p99_latency_kaplan_meier`; it is `None` when the 99th percentile is not identifiable from observed follow-up. The older `p99_latency_censored_proxy` remains descriptive only and must not be called a survival p99.
- Added unit tests for an estimable KM percentile, a non-estimable percentile under censoring, and invalid quantile input.
- Added wound-wait-style and wait-die-style **proxy** policies to the sensitivity grid. These are not faithful implementations of classical prevention algorithms; they are only explicitly labelled heuristic comparators in the synthetic post-detection model.
- Re-ran the expanded sensitivity grid: 72 workload clusters × 3 seeds × 13 policies = 2,808 simulation runs. Results are in `sensitivity_results_updated.csv`; cluster-bootstrap comparisons are in `cluster_bootstrap_stats_updated.csv`.
- Repeated the smoke run twice after the metric schema change; the two new outputs are byte-identical.

## Results caution
In the updated exploratory grid, the wait-die-style proxy has the lowest mean wasted work (62.64) and highest mean throughput (0.1184), but this does **not** establish superiority of the classical wait-die algorithm: the proxy is not a faithful prevention implementation, and all results are synthetic and exploratory. Path A (69.43 wasted work; 0.1143 throughput) is close to adaptive-runtime (69.39; 0.1143) and fixed-weight (69.55; 0.1141); no meaningful superiority is established here.

The KM p99 was estimable in only 29.6%–43.1% of runs, depending on policy. In the remaining runs it is correctly reported as not estimable rather than fabricating a percentile. A longer follow-up horizon / redesigned arrival and censoring protocol is required before making latency claims.

## Still not completed
- Real PostgreSQL/InnoDB policy implementation and TPC-C / skewed key-value experiments.
- Faithful implementations of wound-wait, wait-die, SQL Server, InnoDB, and prior [5] baselines.
- Concurrent independent deadlock generation and resource-instance=4 / broader workload coverage in the full factorial design.
- A preregistered confirmatory study with frozen endpoints, power justification, independent holdout workloads, and external reproduction.
- Formal starvation-freedom / eventual-resolution proof for Path A. The proven invariant is only a bound on regular victim selections under stated assumptions; emergency overrides are outside that bound.
- Final merged manuscript, shortened literature review, first-page contribution statement, and DOI/bibliography verification.

This update improves the simulator and reports but does not make the package Q1-ready.

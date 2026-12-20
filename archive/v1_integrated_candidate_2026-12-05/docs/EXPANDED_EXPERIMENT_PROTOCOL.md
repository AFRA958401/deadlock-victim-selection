# Expanded experiment protocol — preregistration draft (not executed)

Synthetic simulation only. Freeze this protocol and analysis before confirmatory runs; current outputs are exploratory smoke data.

## Endpoints
Primary candidates: (1) wasted work, lower is better; (2) p99 completion latency. Unfinished observations are right-censored. The simulator now emits both `p99_latency_censored_proxy` (descriptive only) and `p99_latency_kaplan_meier` (right-censoring-aware; `None` if the 99th percentile is not identifiable). In the current exploratory grid, KM p99 was estimable in only 29.6%–43.1% of runs; longer follow-up and a prespecified survival-analysis plan are still required.

Practical target proposal: >=10% relative improvement on a preselected primary endpoint and no >5% degradation on the other. This is a proposal and has not been frozen with the supervisor.

## Split and tuning
Split by workload configurations/families (not run rows), using fixed, published assignment and paired seeds. Training: tune weights/cap only; validation: select one policy configuration; test: run once and report. A workload-family split and exploratory tuning script exist (`tune_and_test_weights.py`), but this is not a preregistered confirmatory experiment and should not be treated as one.

## Planned workload conditions
- detection: immediate, periodic interval 5, timeout 10;
- load: 0.25, 0.50, 0.80, 1.20;
- resource types: 3, 5, 8; instances/type: 1, 2, 4;
- ring length: 2, 3, 4, only when <= resource types;
- Poisson arrivals, with deterministic sensitivity;
- same seeds/configurations paired across policies.

## Policies
Random, minimum-cost, lowest-priority, minimum-history, fixed-weight, adaptive-runtime, Path A, SQL-inspired proxy, InnoDB-inspired proxy, small-case oracle, wound-wait-style proxy, and wait-die-style proxy. The latter are not faithful implementations of timestamp-based prevention; they are heuristic comparators only. Prior [5] remains unimplemented until faithfully recovered.

## Outcomes and analysis
Wasted work, throughput, latency/censoring, max wait, high-priority completion, unresolved cycles, emergency victim events, recovery overhead and termination. Use paired effect sizes, 95% CIs, a prespecified multiplicity family, ablation and sensitivity. `paired_analysis.py` provides utility functions but has not been applied to confirmatory data.

## Real-system validation — pending
Implement in PostgreSQL or InnoDB; run reproducible TPC-C and skewed key-value workloads; report engine version, configuration, transaction aborts, throughput, p99, CPU, detection timing and instrumentation overhead. No real-engine experiment has been run.

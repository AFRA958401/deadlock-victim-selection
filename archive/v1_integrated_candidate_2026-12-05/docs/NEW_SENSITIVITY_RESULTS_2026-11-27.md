> Historical note: This report describes the earlier 11-policy, 2,376-run experiment. It is superseded by the latest 14-policy, 3,024-run dataset in FINAL_CHECKLIST_STATUS_2026-11-27.md.

# New sensitivity-grid results (2026-11-27)

**Classification:** exploratory synthetic simulator results; not confirmatory, not real database evidence.

## Design
- 72 workload condition clusters: load {0.4, 0.8, 1.2} × resource count {3, 5} × instances {1, 2} × detection {immediate, periodic, timeout} × cycle length {2, 3}.
- 3 seeds per cluster; 30 jobs; 200-step horizon.
- 11 policies, 2,376 runs total.
- Paired policy comparisons summarized at workload-cluster level, with cluster bootstrap 95% intervals (2,000 resamples). The bootstrap sign p-values are exploratory and Holm-adjusted across the 10 Path A comparisons. No preregistration or independent confirmatory test set was used.

## Mean metrics across all synthetic runs

| Policy | Mean wasted work | Mean throughput | Mean completed | Mean unfinished | Emergency victim events/run | Unresolved checks/run |
|---|---:|---:|---:|---:|---:|---:|
| Path A (emergency fallback) | 69.431 | 0.114 | 22.856 | 7.144 | 0.190 | 0.000 |
| Path A strict cap | 68.380 | 0.114 | 22.773 | 7.227 | 0.000 | 1.509 |
| Adaptive-runtime | 69.394 | 0.114 | 22.861 | 7.139 | 0.000 | 0.000 |
| Fixed-weight | 69.551 | 0.114 | 22.819 | 7.181 | 0.000 | 0.000 |
| Minimum-cost | 70.204 | 0.111 | 22.153 | 7.847 | 0.000 | 0.000 |
| InnoDB-inspired proxy | 70.204 | 0.111 | 22.153 | 7.847 | 0.000 | 0.000 |
| Small-case oracle | 70.204 | 0.111 | 22.153 | 7.847 | 0.000 | 0.000 |
| SQL Server-inspired proxy | 71.292 | 0.111 | 22.264 | 7.736 | 0.000 | 0.000 |
| Lowest-priority | 76.176 | 0.111 | 22.222 | 7.778 | 0.000 | 0.000 |
| Random | 83.843 | 0.107 | 21.319 | 8.681 | 0.000 | 0.000 |
| Minimum-history | 88.806 | 0.106 | 21.144 | 8.856 | 0.000 | 0.000 |

## Paired workload-cluster comparison: Path A minus comparator, wasted work

Negative means Path A's mean wasted work was lower. Intervals crossing zero do not establish a difference in this exploratory analysis.

| Comparator | Mean difference | Cluster-bootstrap 95% CI | Holm-adjusted exploratory p |
|---|---:|---:|---:|
| Minimum-cost | -0.773 | [-2.463, 0.898] | 1.000 |
| Fixed-weight | -0.120 | [-0.801, 0.454] | 1.000 |
| Adaptive-runtime | 0.037 | [-0.167, 0.236] | 1.000 |
| InnoDB-inspired proxy | -0.773 | [-2.458, 0.852] | 1.000 |
| Small-case oracle | -0.773 | [-2.519, 0.806] | 1.000 |
| SQL Server-inspired proxy | -1.861 | [-3.213, -0.569] | 0.012 |
| Lowest-priority | -6.745 | [-8.190, -5.329] | 0.000* |
| Random | -14.412 | [-16.745, -12.236] | 0.000* |
| Minimum-history | -19.375 | [-22.482, -16.157] | 0.000* |
| Path A strict cap | 1.051 | [0.435, 1.732] | 0.000* |

*Numerical zero is rounded; these are bootstrap-sign probabilities, not conventional model-based p-values. Interpret cautiously. This is an exploratory family; Holm adjustment does not turn the study into confirmatory evidence.

## Interpretation
Path A (with emergency override) is close to adaptive-runtime and fixed-weight on wasted work/throughput in this synthetic grid; the cluster-bootstrap intervals do not establish superiority to these. It appears better than random, minimum-history and lowest-priority in this simulator. It is better than the strict-cap version on wasted work, but the strict-cap version has many unresolved deadlock checks. This is an explicit recovery-vs-fairness trade-off, not proof of starvation freedom. The engine-inspired policies are heuristic proxies, and the oracle's results are identical to minimum-cost in this run; this raises a need to audit the oracle's value/coverage before presenting it as a meaningful baseline.

## Limitations
Synthetic simulator only; limited seeds/horizon; no preregistration; no independent confirmation; no faithful engine baseline; no PostgreSQL policy integration; no survival-based latency analysis; the model's transaction/resource abstraction may not represent database behavior. These outputs cannot support a Q1-ready claim.

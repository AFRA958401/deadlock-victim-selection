# Corrected smoke experiment — 2026-11-27

60 runs total: 10 policies × 3 detector modes × 2 seeds; 60 jobs, 3 resource types, 1 instance/type, load=3.0, cycle length=3, horizon=200. Output is synthetic and highly saturated.

The two independently rerun CSVs matched byte-for-byte. Summary means by policy are in `expanded_smoke_summary_current.csv`; run-level data are `expanded_smoke_current.csv`.

Path A, adaptive-runtime and fixed-weight had identical mean wasted work (79.67) and completed jobs (17.83) in this smoke grid. Minimum-cost, InnoDB-inspired, and the qualified small-case oracle had mean wasted work 74.83 and completed jobs 19.17. Average unfinished jobs ranged from 40.83 to 42.67 of 60; p99 proxy was near the 200-unit horizon. No emergency victim events or unresolved checks occurred in these six Path A runs.

This is descriptive smoke evidence only. It is not a confirmatory comparison; no inference, effect size, CI, or claim of superiority should be made from it.

An exploratory paired comparison of Path A vs minimum-cost on the six matched smoke pairs for wasted work estimated mean improvement = -4.83 units (Path A worse), bootstrap 95% CI [-10.33, 0.00], sign-flip p=0.246. This is not confirmatory, is uncorrected for multiple comparisons, and is based on the saturated smoke grid.

# Reproducing the updated synthetic sensitivity results

From the repository root, run:

```bash
python reproduce_sensitivity_all.py
```

This runs the 72-configuration clustered sensitivity grid across 14 policies (default 3 seeds per cluster), then writes:
- `sensitivity_bounded_patha_2026-11-27.csv` — raw run-level outputs;
- `cluster_bootstrap_sensitivity_bounded_patha_2026-11-27.csv` — paired cluster-bootstrap contrasts for Path A against comparators;
- `policy_summary_sensitivity_bounded_patha_2026-11-27.csv` — per-policy means and termination/KM-p99 diagnostics.

The script accepts `--seeds`, `--horizon`, `--jobs`, `--boot`, and `--prefix`. The outputs are deterministic for fixed arguments and fixed Python/numpy behavior. These are exploratory synthetic results, not a preregistered confirmatory study or database benchmark. The raw simulator and script are part of this repository.

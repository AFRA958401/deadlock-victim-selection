"""Regenerate manuscript Tables 1-6 (legacy study) from run-level CSV files.

Usage: python analysis/legacy_tables.py --data data/legacy --out results/tables

Table 3 uses exactly the bootstrap order and seed of the v1 analyze_results.py, so its values
are unchanged. Table 6 now uses the same nested two-stage bootstrap as Table 3 (v1 age_compare.py
resampled one shared set of seed indices across all configurations, which did not match the
procedure stated in the paper). Wilcoxon/Holm/rank-biserial values of Table 6 are unaffected.
"""
import argparse, sys
from pathlib import Path
import numpy as np, pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stats_utils as su  # noqa: E402

METRICS = {"Recovery cost": "recovery_cost", "Work lost": "work_lost", "Terminated processes": "terminated",
           "Recovery time": "recovery_time", "Throughput": "throughput", "Repeat proxy": "repeat_proxy",
           "Max victimisations": "max_victimisations", "Jain progress fairness": "jain"}
BASELINES = ["Minimum Cost", "Lowest Priority", "Minimum History", "Fixed Weight"]
POLICY_ORDER = ["Adaptive", "Fixed Weight", "Lowest Priority", "Minimum Cost", "Minimum History"]
SUPP_ORDER = ["Adaptive", "Ablation - cost", "Ablation - history", "Ablation - priority",
              "Ablation - resource", "AdaptiveHighWeights", "AdaptiveLowWeights"]


def paired_table(df, proposed, comparators, seed, B=su.DEFAULT_B):
    rng = np.random.default_rng(seed)
    rows = []
    for label, col in METRICS.items():
        for base in comparators:
            r = su.compare(df, col, proposed, base, rng, B)
            rows.append({"Metric": label, "Comparison": f"{proposed} vs {base}", **r})
    t = pd.DataFrame(rows)
    t["p_holm"] = su.holm(t["p_raw"])
    t["significant"] = np.where(t["p_holm"] < 0.05, "Yes", "No")
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/legacy")
    ap.add_argument("--out", default="results/tables")
    a = ap.parse_args()
    d, out = Path(a.data), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    main_df = pd.read_csv(d / "main/results_main.csv")
    supp = pd.read_csv(d / "supplementary/results_supplementary.csv")
    age = pd.read_csv(d / "age_baseline/results_age_baseline.csv")

    m = main_df.groupby("policy").mean(numeric_only=True).loc[POLICY_ORDER]
    m[["completed", "terminated", "throughput", "recovery_cost", "work_lost", "recovery_time", "jain"]] \
        .to_csv(out / "table1_main_means.csv", float_format="%.6f")
    m[["unfinished", "repeat_proxy", "max_victimisations", "mean_turnaround", "p95_turnaround", "p99_turnaround"]] \
        .to_csv(out / "table2_completion_turnaround.csv", float_format="%.6f")

    t3 = paired_table(main_df, "Adaptive", BASELINES, su.DEFAULT_SEED)
    t3.to_csv(out / "table3_paired_comparisons.csv", index=False, float_format="%.8f")

    t4 = supp.groupby("policy")[["recovery_cost", "work_lost", "terminated", "repeat_proxy", "jain",
                                 "p95_turnaround"]].mean().loc[SUPP_ORDER]
    t4.to_csv(out / "table4_ablation_means.csv", float_format="%.6f")

    for by, name in [("n_processes", "table5a_by_process_count.csv"), ("contention", "table5b_by_contention.csv")]:
        g = main_df.groupby(["policy", by])[["recovery_cost", "terminated"]].mean().unstack(by)
        g.loc[POLICY_ORDER].to_csv(out / name, float_format="%.6f")
    main_df.groupby("contention")[["recovery_cost", "work_lost", "jain"]].mean() \
        .to_csv(out / "text_by_contention_all_policies.csv", float_format="%.6f")

    both = pd.concat([main_df[main_df.policy == "Adaptive"], age], ignore_index=True)
    t6 = paired_table(both, "Adaptive", ["Youngest First"], su.DEFAULT_SEED)
    means = both.groupby("policy").mean(numeric_only=True)
    t6.insert(2, "adaptive_mean", [means.loc["Adaptive", METRICS[x]] for x in t6.Metric])
    t6.insert(3, "youngest_first_mean", [means.loc["Youngest First", METRICS[x]] for x in t6.Metric])
    t6.to_csv(out / "table6_age_baseline.csv", index=False, float_format="%.8f")
    print(f"Tables 1-6 written to {out}; Holm-significant in Table 3: {(t3.significant == 'Yes').sum()}")


if __name__ == "__main__":
    main()

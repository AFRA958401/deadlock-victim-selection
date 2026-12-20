"""Regenerate supplementary Figures S1 and S2 (legacy study; v1 Figures 4-5, not in the paper body) from the run-level main dataset.
Usage: python analysis/legacy_figures.py --data data/legacy --out results/figures"""
import argparse
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--data", default="data/legacy"); ap.add_argument("--out", default="results/figures")
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    main_df = pd.read_csv(Path(a.data) / "main" / "results_main.csv")
    fig4 = main_df.groupby(["contention", "policy"], as_index=False)["recovery_cost"].mean()
    fig, ax = plt.subplots(figsize=(7.2, 4.5))
    for policy, group in fig4.groupby("policy"):
        group = group.sort_values("contention")
        ax.plot(group["contention"], group["recovery_cost"], marker="o", label=policy)
    ax.set_title("Mean recovery cost across contention levels")
    ax.set_xlabel("Contention probability"); ax.set_ylabel("Mean recovery cost (model units)")
    ax.legend(fontsize=8); ax.grid(True, alpha=0.25); fig.tight_layout()
    fig.savefig(out / "supp_figS1_recovery_cost_by_contention.png", dpi=300); plt.close(fig)
    fig5 = main_df.groupby("policy", as_index=False)["p95_turnaround"].mean()
    fig, ax = plt.subplots(figsize=(7.2, 4.5))
    ax.bar(fig5["policy"], fig5["p95_turnaround"])
    ax.set_title("Mean 95th-percentile turnaround by policy"); ax.set_ylabel("Mean run-level 95th-percentile turnaround")
    ax.tick_params(axis="x", rotation=20); fig.tight_layout()
    fig.savefig(out / "supp_figS2_p95_turnaround_by_policy.png", dpi=300); plt.close(fig)
    print("Figures S1-S2 written to", out)

if __name__ == "__main__":
    main()

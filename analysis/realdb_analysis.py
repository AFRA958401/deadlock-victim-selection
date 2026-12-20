"""Analyse the real-DBMS experiment R1 as specified in ANALYSIS_PLAN_REALDB.md.

Usage: python analysis/realdb_analysis.py --data data/realdb/r1_results.csv --out results
Writes results/tables/realdb_*.csv, results/figures/paper_fig_realdb.png and results/key_numbers_realdb.json.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np, pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stats_utils as su  # noqa: E402

CFG = ("clients", "hot", "k")
OTHERS = ["Fixed Weight", "Minimum Cost", "Lowest Priority", "Minimum History", "Youngest First", "Random",
          "Tuned Weight", "Wait-Die", "Wound-Wait", "PostgreSQL native"]
METRICS = {"Throughput (commits/s)": "throughput", "p95 latency (ms)": "lat_p95_ms",
           "Aborts per 1,000 commits": "aborts_per_1000_commits", "Terminated transactions": "terminated",
           "Work lost (ms)": "work_lost_ms"}
ORDER = ["Adaptive"] + OTHERS
BLUE, INK, INK2, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/realdb/r1_results.csv")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    out = Path(a.out); (out / "tables").mkdir(parents=True, exist_ok=True); (out / "figures").mkdir(parents=True, exist_ok=True)
    full = pd.read_csv(a.data)
    err = full["errors"].fillna(0) > 0
    df = full[~err].copy()          # plan: runs in which a client thread failed are excluded and reported
    K = dict(runs=len(full), runs_with_client_errors=int(err.sum()), runs_analysed=len(df),
             configs=int(df.groupby(list(CFG)).ngroups),
             excluded_runs=full.loc[err, ["policy", *CFG, "seed", "errors", "first_error"]].to_dict(orient="records"),
             runs_without_commits=int((df.commits == 0).sum()))

    def family(data):
        rng = np.random.default_rng(su.DEFAULT_SEED)
        rows = []
        for label, col in METRICS.items():
            for base in OTHERS:
                r = su.compare(data, col, "Adaptive", base, rng, cfg_cols=CFG, allow_unpaired=True)
                rows.append({"Metric": label, "Comparison": f"Adaptive vs {base}", **r})
        t = pd.DataFrame(rows)
        t["p_holm"] = su.holm(t.p_raw)
        t["significant"] = np.where(t.p_holm < 0.05, "Yes", "No")
        return t

    t = family(df)
    t.to_csv(out / "tables/realdb_familyR.csv", index=False, float_format="%.8f")
    K["familyR_significant"] = int((t.significant == "Yes").sum())
    if err.any():   # sensitivity check, not part of the plan: include the excluded runs
        t2 = family(full)
        t2.to_csv(out / "tables/realdb_familyR_including_error_runs.csv", index=False, float_format="%.8f")
        K["familyR_significant_including_error_runs"] = int((t2.significant == "Yes").sum())
        K["familyR_decisions_changed_including_error_runs"] = int((t2.significant != t.significant).sum())

    means = df.groupby("policy")[["throughput", "lat_p95_ms", "lat_p50_ms", "aborts_per_1000_commits", "terminated",
                                  "work_lost_ms", "measured_blocked_fraction", "max_victimisations"]].mean().loc[ORDER]
    # throughput and p95 relative to PostgreSQL native within each (configuration, seed) run block
    piv = df.pivot_table(index=list(CFG) + ["seed"], columns="policy", values=["throughput", "lat_p95_ms"])
    rel_t = piv["throughput"].div(piv["throughput"]["PostgreSQL native"], axis=0)
    rel_l = piv["lat_p95_ms"].div(piv["lat_p95_ms"]["PostgreSQL native"], axis=0)
    # geometric means: arithmetic means of ratios are dominated by the saturated configurations
    means["throughput_vs_native_geomean"] = np.exp(np.log(rel_t).mean()).loc[ORDER]
    means["p95_vs_native_geomean"] = np.exp(np.log(rel_l).mean()).loc[ORDER]
    means.to_csv(out / "tables/realdb_policy_means.csv", float_format="%.4f")

    # equivalence of Adaptive and Fixed Weight throughput within +/-5% per configuration
    ad = df[df.policy == "Adaptive"].groupby(list(CFG)).throughput.mean()
    fw = df[df.policy == "Fixed Weight"].groupby(list(CFG)).throughput.mean()
    reld = ((ad - fw) / fw * 100).to_numpy()
    K["equivalence_throughput_adaptive_fixed"] = dict(margin_pct=5.0, mean_rel_diff_pct=float(reld.mean()),
                                                      min_pct=float(reld.min()), max_pct=float(reld.max()),
                                                      tost_p=su.tost_paired(reld, 5.0))
    adr = df[df.policy == "Adaptive"]
    K["adaptive_decisions"] = int(adr.decisions.sum())
    K["adaptive_agree_fixed_share"] = float(adr.adaptive_agree_fixed.sum() / max(1, adr.decisions.sum()))
    K["adaptive_agree_mincost_share"] = float(adr.adaptive_agree_mincost.sum() / max(1, adr.decisions.sum()))
    K["mean_candidates"] = float((adr.mean_candidates * adr.decisions).sum() / max(1, adr.decisions.sum()))
    ext = df[df.policy != "PostgreSQL native"]          # the blocked fraction is measured by the external resolver
    K["blocked_fraction_by_config"] = {f"c{c}_h{h}_k{k}": float(v) for (c, h, k), v in
                                       ext.groupby(list(CFG)).measured_blocked_fraction.mean().items()}
    cm = df.groupby(list(CFG) + ["policy"]).throughput.mean().unstack("policy")[ORDER]
    cm.to_csv(out / "tables/realdb_config_throughput.csv", float_format="%.3f")
    K["native_deadlocks_total"] = int(df[df.policy == "PostgreSQL native"].native_deadlocks.sum())
    K["recancels_total"] = int(df.get("recancels", pd.Series(dtype=float)).fillna(0).sum())
    K["means"] = means.round(4).to_dict(orient="index")
    rk = means.throughput.sort_values(ascending=False)
    K["throughput_rank"] = list(rk.index)
    (out / "key_numbers_realdb.json").write_text(json.dumps(K, indent=2, default=float))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap, Normalize
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})
    # per-configuration throughput of each policy relative to Adaptive, configurations ordered by contention
    bfc = ext.groupby(list(CFG)).measured_blocked_fraction.mean()
    order_cfg = bfc.sort_values(ascending=False).index
    cmx = cm.loc[order_cfg]
    pct = (cmx[OTHERS].div(cmx["Adaptive"], axis=0) - 1) * 100
    pct.to_csv(out / "tables/realdb_throughput_pct_vs_adaptive.csv", float_format="%.2f")
    L = np.log2(cmx[OTHERS].div(cmx["Adaptive"], axis=0)).to_numpy()
    cmap = LinearSegmentedColormap.from_list("div", ["#ec4647", "#efefef", "#257de0"])
    cmap.set_bad("#ffffff")
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    ax.imshow(np.ma.masked_invalid(L), cmap=cmap, norm=Normalize(-1.5, 1.5), aspect="auto")
    for i in range(L.shape[0]):
        for j in range(L.shape[1]):
            v = pct.iloc[i, j]
            lab = "n/a" if np.isnan(v) else ("0%" if round(v) == 0 else f"{round(v):+d}%")
            ax.text(j, i, lab, ha="center", va="center", fontsize=6.6,
                    color=INK2 if np.isnan(v) else INK)
    ax.set_xticks(range(len(OTHERS)))
    ax.set_xticklabels([o.replace(" ", "\n", 1) if o != "PostgreSQL native" else "PostgreSQL\nnative" for o in OTHERS],
                       fontsize=6.8)
    ax.set_yticks(range(len(order_cfg)))
    ax.set_yticklabels([f"{c} clients, {h} rows, k={k}  ({bfc.loc[(c, h, k)]:.2f})" for c, h, k in order_cfg],
                       fontsize=6.8)
    ax.tick_params(length=0, colors=INK2)
    ax.xaxis.tick_top()
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks(np.arange(-0.5, len(OTHERS)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(order_cfg)), minor=True)
    ax.grid(which="minor", color="#ffffff", linewidth=2)
    ax.tick_params(which="minor", length=0)
    fig.text(0.01, 0.012, "Throughput relative to Adaptive in the same configuration (blue higher, red lower); rows ordered by "
             "measured blocked fraction (in brackets).", fontsize=6.4, color=INK2)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(out / "figures/paper_fig_realdb.png", dpi=300)
    plt.close(fig)
    print({k: K[k] for k in ("runs", "runs_with_client_errors", "configs", "familyR_significant",
                             "adaptive_agree_fixed_share")})


if __name__ == "__main__":
    main()

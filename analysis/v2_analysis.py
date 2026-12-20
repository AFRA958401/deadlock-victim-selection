"""Analyse the v2.0.0 experiments exactly as specified in ANALYSIS_PLAN.md.

Usage: python analysis/v2_analysis.py --data data/v2 --legacy data/legacy --out results

Writes results/tables/v2_*.csv, results/figures/paper_fig4-8_*.png and results/key_numbers.json
(every number quoted in the manuscript's new sections is taken from that file).
"""
import argparse, json, sys
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stats_utils as su  # noqa: E402
from legacy_tables import METRICS, paired_table  # noqa: E402

BASE4 = ["Minimum Cost", "Lowest Priority", "Minimum History", "Fixed Weight"]
NEW5 = ["Youngest First", "Random", "Wait-Die", "Wound-Wait", "Tuned Weight"]
ALL9 = ["Fixed Weight", "Minimum Cost", "Lowest Priority", "Minimum History", "Youngest First", "Random",
        "Tuned Weight", "Wait-Die", "Wound-Wait"]
RECOVERY_POLICIES = ["Adaptive", "Fixed Weight", "Minimum Cost", "Lowest Priority", "Minimum History",
                     "Youngest First", "Random", "Tuned Weight"]
E3_METRICS = {"Recovery cost": "recovery_cost", "Work lost": "work_lost", "Terminated processes": "terminated",
              "Throughput": "throughput", "Jain progress fairness": "jain"}
E3_CFG = ["instances", "arrival", "skew", "detection", "n_processes", "n_resources", "contention"]
V1_SIGNIFICANT = [("Work lost", "Minimum History", -1), ("Terminated processes", "Minimum Cost", -1),
                  ("Terminated processes", "Lowest Priority", -1), ("Recovery time", "Minimum Cost", -1),
                  ("Max victimisations", "Minimum Cost", -1), ("Max victimisations", "Lowest Priority", -1),
                  ("Max victimisations", "Minimum History", +1)]
EQUIV_MARGIN = 3.0
BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"


def family(df, comparators, metrics, cfg_cols, seed=su.DEFAULT_SEED):
    rng = np.random.default_rng(seed)
    rows = []
    for label, col in metrics.items():
        for base in comparators:
            r = su.compare(df, col, "Adaptive", base, rng, cfg_cols=cfg_cols)
            rows.append({"Metric": label, "Comparison": f"Adaptive vs {base}", **r})
    t = pd.DataFrame(rows)
    t["p_holm"] = su.holm(t.p_raw)
    t["significant"] = np.where(t.p_holm < 0.05, "Yes", "No")
    return t


def replication(t, name):
    out = []
    for metric, base, sign in V1_SIGNIFICANT:
        r = t[(t.Metric == metric) & (t.Comparison == f"Adaptive vs {base}")].iloc[0]
        ok = np.sign(r.mean_difference) == sign and r.p_holm < 0.05
        out.append({"v1 finding": f"{metric}: Adaptive vs {base}", "v1 sign": "+" if sign > 0 else "-",
                    f"{name} mean difference": r.mean_difference, f"{name} Holm p": r.p_holm,
                    f"{name} replicated": "Yes" if ok else "No"})
    return pd.DataFrame(out)


def policy_means(df, cols):
    return df.groupby("policy")[cols].mean()


def style(ax):
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#999999")
    ax.tick_params(colors=INK2, labelsize=8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/v2")
    ap.add_argument("--legacy", default="data/legacy")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    D, OUT = Path(a.data), Path(a.out)
    T, F = OUT / "tables", OUT / "figures"
    T.mkdir(parents=True, exist_ok=True); F.mkdir(parents=True, exist_ok=True)
    e1, e2, e3, e4, e6 = (pd.read_csv(D / f"{e}/results.csv") for e in ("e1", "e2", "e3", "e4", "e6"))
    tuning = json.loads((D / "e5/selected_weights.json").read_text())
    grid = pd.read_csv(D / "e5/grid_train_summary.csv")
    legacy_main = pd.read_csv(Path(a.legacy) / "main/results_main.csv")
    K = {"tuning": tuning}

    # ---------------- sanity: E6 reproduces the published runs for the legacy policies
    key = ["policy", "n_processes", "n_resources", "contention", "seed"]
    m = legacy_main.merge(e6, on=key, suffixes=("_v1", "_e6"))
    same = all(np.allclose(m[f"{c}_v1"], m[f"{c}_e6"], equal_nan=True) for c in METRICS.values())
    K["e6_matches_published_runs"] = bool(same and len(m) == len(legacy_main))

    # ---------------- E5 tuning summary
    g = grid.copy()
    g["history_weight"] = g.policy.str[2:-1].str.split(",").str[1].astype(float)
    hist_best = g[g.history_weight >= 0.2].iloc[0]
    K["tuning_best_with_history"] = dict(policy=hist_best.policy, train_recovery_cost=float(hist_best.recovery_cost),
                                         train_terminated=float(hist_best.terminated), rank=int(hist_best.rank_train))
    K["tuning_v1_fixed_weight_rank"] = int(g.loc[g.policy == "W[0.4,0.3,0.2,0.1]", "rank_train"].iloc[0]) \
        if (g.policy == "W[0.4,0.3,0.2,0.1]").any() else None
    g.head(15).to_csv(T / "v2_e5_tuning_top15.csv", index=False)

    # ---------------- E1 confirmatory replication
    f1 = family(e1, BASE4, METRICS, ["n_processes", "n_resources", "contention"])
    f1.to_csv(T / "v2_e1_F1_confirmatory.csv", index=False, float_format="%.8f")
    rep1 = replication(f1, "E1")
    _, arrays = su.paired_arrays(e1, "recovery_cost", "Adaptive", "Fixed Weight")
    cfgd = np.array([x.mean() for x in arrays])
    boot = su.two_stage_bootstrap(arrays, np.random.default_rng(su.DEFAULT_SEED))
    K["equivalence_adaptive_vs_fixed"] = dict(margin=EQUIV_MARGIN, mean_difference=float(cfgd.mean()),
                                              ci90=[float(np.percentile(boot, 5)), float(np.percentile(boot, 95))],
                                              tost_p=su.tost_paired(cfgd, EQUIV_MARGIN))
    f2 = family(e1, NEW5, METRICS, ["n_processes", "n_resources", "contention"])
    f2.to_csv(T / "v2_e1_F2_new_baselines.csv", index=False, float_format="%.8f")
    pm_cols = ["recovery_cost", "work_lost", "terminated", "throughput", "jain", "max_victimisations",
               "p95_turnaround", "completed"]
    order = ["Adaptive"] + ALL9
    pm1 = policy_means(e1, pm_cols).loc[order]
    pm1.to_csv(T / "v2_e1_policy_means.csv", float_format="%.6f")

    # ---------------- E2 restart semantics
    f3 = family(e2, BASE4, METRICS, ["n_processes", "n_resources", "contention"])
    f3.to_csv(T / "v2_e2_F3_back_of_queue.csv", index=False, float_format="%.8f")
    rep = rep1.merge(replication(f3, "E2"), on=["v1 finding", "v1 sign"])
    rep.to_csv(T / "v2_replication_summary.csv", index=False, float_format="%.6f")
    rg = e6.groupby("policy").agg(regrants=("immediate_regrants", "sum"), events=("recovery_time", "sum"),
                                  runs=("seed", "size")).loc[order]
    rg["regrants_per_100_victim_events"] = 100 * rg.regrants / rg.events
    rg["runs_with_regrant_share"] = e6.assign(x=e6.immediate_regrants > 0).groupby("policy").x.mean().loc[order]
    cost_cmp = pd.DataFrame({"legacy_restart": e6.groupby("policy").recovery_cost.mean(),
                             "back_of_queue": e2.groupby("policy").recovery_cost.mean(),
                             "legacy_terminated": e6.groupby("policy").terminated.mean(),
                             "back_terminated": e2.groupby("policy").terminated.mean()}).loc[order]
    rg = rg.join(cost_cmp)
    rg.to_csv(T / "v2_e2_regrants_and_restart_effect.csv", float_format="%.6f")
    rec = rg.loc[RECOVERY_POLICIES]
    K["regrants"] = dict(per_100_events_min=float(rec.regrants_per_100_victim_events.min()),
                         per_100_events_max=float(rec.regrants_per_100_victim_events.max()),
                         adaptive_per_100=float(rg.loc["Adaptive", "regrants_per_100_victim_events"]),
                         cost_change_pct_min=float(((rec.back_of_queue / rec.legacy_restart) - 1).min() * 100),
                         cost_change_pct_max=float(((rec.back_of_queue / rec.legacy_restart) - 1).max() * 100))

    # ---------------- E3 extended workloads
    fac = e3[e3["slice"] == "factorial"].copy()
    f4 = family(fac, ALL9, E3_METRICS, E3_CFG)
    f4.to_csv(T / "v2_e3_F4_extended.csv", index=False, float_format="%.8f")
    pm3 = policy_means(fac, pm_cols + ["measured_blocked_fraction", "deadlocks_detected"]).loc[order]
    pm3.to_csv(T / "v2_e3_policy_means.csv", float_format="%.6f")
    cl = fac.groupby(E3_CFG + ["policy"]).recovery_cost.mean().unstack("policy")
    best = cl[RECOVERY_POLICIES].idxmin(axis=1).value_counts().reindex(RECOVERY_POLICIES, fill_value=0)
    best_all = cl[order].idxmin(axis=1).value_counts().reindex(order, fill_value=0)
    pd.DataFrame({"best_among_recovery_policies": best, "best_among_all_policies": best_all}) \
        .reindex(order).fillna(0).astype(int).to_csv(T / "v2_e3_best_policy_counts.csv")
    K["e3_clusters"] = int(len(cl))
    K["e3_best_counts_recovery"] = {k: int(v) for k, v in best.items()}
    K["e3_best_counts_all"] = {k: int(v) for k, v in best_all.items()}
    het = []
    rng = np.random.default_rng(su.DEFAULT_SEED)
    for factor in E3_CFG:
        for level, sub in fac.groupby(factor):
            for base in ("Minimum Cost", "Fixed Weight", "Wound-Wait", "Tuned Weight"):
                r = su.compare(sub, "recovery_cost", "Adaptive", base, rng, cfg_cols=E3_CFG)
                het.append(dict(factor=factor, level=level, comparator=base, mean_difference=r["mean_difference"],
                                ci_low=r["ci_low"], ci_high=r["ci_high"], n_clusters=r["n_configs"],
                                adaptive_lower_share=r["wins"] / r["n_configs"]))
    het = pd.DataFrame(het)
    het.to_csv(T / "v2_e3_heterogeneity.csv", index=False, float_format="%.6f")
    scale = e3[e3["slice"] == "scale_n200"]
    policy_means(scale, ["recovery_cost", "terminated", "throughput", "completed", "unfinished", "jain"]) \
        .loc[order].to_csv(T / "v2_e3b_scale_n200_means.csv", float_format="%.6f")
    K["e3_deadlocks_under_prevention"] = int(e3[e3.policy.isin(["Wait-Die", "Wound-Wait"])].deadlocks_detected.sum())
    mc = fac.groupby("contention").measured_blocked_fraction.mean()
    K["e3_measured_blocked_fraction_by_C"] = {str(k): float(v) for k, v in mc.items()}

    # ---------------- E4 sensitivity
    sens = []
    rng = np.random.default_rng(su.DEFAULT_SEED)
    for (factor, level), sub in e4.groupby(["factor", "level"]):
        for base in ("Minimum Cost", "Fixed Weight"):
            for metric in ("recovery_cost", "terminated"):
                r = su.compare(sub, metric, "Adaptive", base, rng)
                sens.append(dict(factor=factor, level=level, comparator=base, metric=metric,
                                 mean_difference=r["mean_difference"], ci_low=r["ci_low"], ci_high=r["ci_high"]))
    sens = pd.DataFrame(sens)
    sens.to_csv(T / "v2_e4_sensitivity.csv", index=False, float_format="%.6f")

    # ---------------- E6 fairness of the published runs
    fair_cols = ["procs_victimised_2plus", "procs_victimised_3plus", "victim_gini", "max_wait",
                 "long_wait_unfinished", "high_priority_terminated", "terminated", "measured_blocked_fraction"]
    fair = policy_means(e6, fair_cols).loc[order]
    fair.to_csv(T / "v2_e6_fairness.csv", float_format="%.6f")
    blk = e6.groupby("contention").measured_blocked_fraction.mean()
    K["e6_measured_blocked_fraction_by_C"] = {str(k): float(v) for k, v in blk.items()}
    K["e6_long_wait_unfinished_total"] = int(e6.long_wait_unfinished.sum())
    K["e6_runs_with_long_wait"] = float((e6.long_wait_unfinished > 0).mean())

    # ---------------- key numbers for the text
    def row(t, metric, base):
        r = t[(t.Metric == metric) & (t.Comparison == f"Adaptive vs {base}")].iloc[0]
        return dict(diff=float(r.mean_difference), lo=float(r.ci_low), hi=float(r.ci_high), holm=float(r.p_holm),
                    rb=float(r.rank_biserial), sig=r.significant)
    K["F1_significant"] = int((f1.significant == "Yes").sum())
    K["F1_replicated"] = int((rep["E1 replicated"] == "Yes").sum())
    K["F3_replicated"] = int((rep["E2 replicated"] == "Yes").sum())
    K["F2_significant"] = int((f2.significant == "Yes").sum())
    K["F4_significant"] = int((f4.significant == "Yes").sum())
    K["F1"] = {f"{mt}|{b}": row(f1, mt, b) for mt in METRICS for b in BASE4}
    K["F2"] = {f"{mt}|{b}": row(f2, mt, b) for mt in METRICS for b in NEW5}
    K["F3"] = {f"{mt}|{b}": row(f3, mt, b) for mt in METRICS for b in BASE4}
    K["F4"] = {f"{mt}|{b}": row(f4, mt, b) for mt in E3_METRICS for b in ALL9}
    K["e1_means"] = pm1.round(6).to_dict(orient="index")
    K["e3_means"] = pm3.round(6).to_dict(orient="index")
    (OUT / "key_numbers.json").write_text(json.dumps(K, indent=2, default=float))

    # ---------------- figures
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 9,
                         "axes.labelcolor": INK2, "text.color": INK})

    # Figure 6: forest plot, recovery cost difference vs detection-and-recovery comparators
    rec_comps = [c for c in ALL9 if c not in ("Wait-Die", "Wound-Wait")]
    panels = [("E1 fresh seeds", pd.concat([f1, f2]), BASE4 + ["Youngest First", "Random", "Tuned Weight"]),
              ("E2 back-of-queue", f3, BASE4),
              ("E3 extended", f4, rec_comps)]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.1), sharex=True)
    for ax, (title, t, comps) in zip(axes, panels):
        t = t[t.Metric == "Recovery cost"].set_index("Comparison").loc[[f"Adaptive vs {c}" for c in comps]]
        nmax = max(len(BASE4) + 3, len(rec_comps))
        y = np.arange(len(t))[::-1] + (nmax - len(t))
        ax.errorbar(t.mean_difference, y, xerr=[t.mean_difference - t.ci_low, t.ci_high - t.mean_difference],
                    fmt="o", color=BLUE, ecolor=BLUE, elinewidth=2, capsize=0, markersize=5)
        ax.axvline(0, color="#999999", linewidth=1)
        ax.set_yticks(y)
        ax.set_yticklabels([c.replace("Adaptive vs ", "") + (" *" if s_ == "Yes" else "")
                            for c, s_ in zip(t.index, t.significant)], fontsize=7.5)
        ax.set_ylim(-0.6, max(len(BASE4) + 3, len(rec_comps)) - 0.4)
        ax.set_title(title, loc="left", fontsize=8)
        ax.set_xlabel("Difference", fontsize=7.5)
        style(ax)
    fig.text(0.01, 0.01, "Adaptive minus comparator, recovery cost (model units), 95% bootstrap CI; negative = Adaptive lower; "
             "* Holm p < 0.05.", fontsize=6.8, color=INK2)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(F / "paper_fig4_recovery_cost_forest.png", dpi=300)
    plt.close(fig)

    # Figure 7: recovery cost vs terminations trade-off (detection-and-recovery policies)
    from adjustText import adjust_text
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2))
    for ax, (title, pm) in zip(axes, [("E1  legacy model, seeds 100-129", pm1), ("E3  extended workloads", pm3)]):
        pm = pm.loc[RECOVERY_POLICIES]
        ax.scatter(pm.terminated, pm.recovery_cost, s=36, color=BLUE, edgecolor="white", linewidth=1.5, zorder=3)
        texts = [ax.text(r.terminated, r.recovery_cost, p, fontsize=7,
                         color=INK if p in ("Adaptive", "Tuned Weight") else INK2,
                         fontweight="bold" if p in ("Adaptive", "Tuned Weight") else "normal")
                 for p, r in pm.iterrows()]
        lo, hi = pm.recovery_cost.min(), pm.recovery_cost.max()
        ax.set_ylim(lo - 0.15 * (hi - lo), hi + 0.25 * (hi - lo))
        ax.set_xlim(-0.2, pm.terminated.max() + 0.8)
        adjust_text(texts, ax=ax, x=pm.terminated.values, y=pm.recovery_cost.values,
                    arrowprops=dict(arrowstyle="-", color="#bbbbbb", lw=0.6), expand=(1.3, 1.6))
        ax.set_xlabel("Mean terminated processes per run", fontsize=7.5)
        ax.set_ylabel("Mean recovery cost (model units)", fontsize=7.5)
        ax.set_title(title, loc="left", fontsize=8.5)
        ax.grid(color=GRID, linewidth=0.8); ax.set_axisbelow(True)
        for s_ in ("top", "right"):
            ax.spines[s_].set_visible(False)
        ax.tick_params(colors=INK2, labelsize=7.5)
    fig.tight_layout()
    fig.savefig(F / "paper_fig7_cost_termination_tradeoff.png", dpi=300)
    plt.close(fig)

    # Figure 8: heterogeneity of Adaptive minus Minimum Cost / Fixed Weight across factor levels
    names = {"instances": "Units per resource type", "arrival": "Arrival pattern", "skew": "Hotspot skew",
             "detection": "Detection trigger", "n_processes": "Processes", "n_resources": "Resource types",
             "contention": "Second-request probability C"}
    fig, axes = plt.subplots(2, 4, figsize=(7.2, 4.6), sharey=True)
    axes = axes.ravel()
    for ax, factor in zip(axes, E3_CFG):
        sub = het[het.factor == factor]
        levels = list(dict.fromkeys(sub.level))
        x = np.arange(len(levels))
        for off, base, col, mk in ((-0.12, "Minimum Cost", BLUE, "o"), (0.12, "Fixed Weight", ORANGE, "s")):
            s_ = sub[sub.comparator == base].set_index("level").loc[levels]
            ax.errorbar(x + off, s_.mean_difference, yerr=[s_.mean_difference - s_.ci_low, s_.ci_high - s_.mean_difference],
                        fmt=mk, color=col, elinewidth=2, capsize=0, markersize=4.5, label=f"Adaptive minus {base}")
        ax.axhline(0, color="#999999", linewidth=1)
        ax.set_xticks(x); ax.set_xticklabels([str(l) for l in levels], fontsize=7)
        ax.set_xlim(-0.5, len(levels) - 0.5)
        ax.set_title(names[factor], fontsize=7.5, loc="left")
        ax.grid(axis="y", color=GRID, linewidth=0.8); ax.set_axisbelow(True)
        for s__ in ("top", "right"):
            ax.spines[s__].set_visible(False)
        ax.tick_params(colors=INK2, labelsize=7)
    axes[0].set_ylabel("Recovery cost difference", fontsize=7.5)
    axes[4].set_ylabel("Recovery cost difference", fontsize=7.5)
    handles, labels = axes[0].get_legend_handles_labels()
    axes[7].axis("off")
    axes[7].legend(handles, labels, fontsize=7, frameon=False, loc="center")
    axes[7].text(0.5, 0.18, "95% two-stage bootstrap CI\nNegative = Adaptive lower", ha="center",
                 fontsize=6.8, color=INK2, transform=axes[7].transAxes)
    fig.tight_layout()
    fig.savefig(F / "paper_fig5_heterogeneity_extended.png", dpi=300)
    plt.close(fig)

    # Figure 10: post-hoc mechanism check (completed processes per run)
    ph_path = D / "posthoc_mechanism/results.csv"
    if ph_path.exists():
        ph = pd.read_csv(ph_path)
        g2 = ph.groupby(["policy", "detection"]).completed.mean()
        items = [("Minimum Cost, stall detection", g2[("Minimum Cost", "stall")]),
                 ("Fixed Weight, stall detection", g2[("Fixed Weight", "stall")]),
                 ("Adaptive, stall detection", g2[("Adaptive", "stall")]),
                 ("Minimum Cost, immediate detection", g2[("Minimum Cost", "immediate")]),
                 ("Fixed Weight, immediate detection", g2[("Fixed Weight", "immediate")]),
                 ("Adaptive, immediate detection", g2[("Adaptive", "immediate")]),
                 ("Wound-Wait (prevention)", g2[("Wound-Wait", "stall")])]
        K["posthoc_completed"] = {k: float(v) for k, v in items}
        fig, ax = plt.subplots(figsize=(7.2, 2.6))
        y = np.arange(len(items))[::-1]
        ax.barh(y, [v for _, v in items], height=0.55, color=BLUE)
        for yi, (_, v) in zip(y, items):
            ax.text(v + 0.4, yi, f"{v:.1f}", va="center", fontsize=7.5, color=INK)
        ax.set_yticks(y); ax.set_yticklabels([k for k, _ in items], fontsize=7.5)
        ax.set_xlabel("Mean completed processes per run (legacy configurations, seeds 300-309)", fontsize=7.5)
        ax.set_xlim(0, max(v for _, v in items) * 1.12)
        ax.grid(axis="x", color=GRID, linewidth=0.8); ax.set_axisbelow(True)
        for s_ in ("top", "right"):
            ax.spines[s_].set_visible(False)
        ax.tick_params(colors=INK2, labelsize=7.5)
        fig.tight_layout()
        fig.savefig(F / "paper_fig6_detection_vs_prevention.png", dpi=300)
        plt.close(fig)
        (OUT / "key_numbers.json").write_text(json.dumps(K, indent=2, default=float))

    # Figure 9: sensitivity to penalties and the victim cap
    titles = {"restart_penalty": "Restart penalty", "termination_penalty": "Termination penalty",
              "max_victims": "Victim cap"}
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.0), sharex="col")
    for j, factor in enumerate(titles):
        for i, metric in enumerate(("recovery_cost", "terminated")):
            ax = axes[i, j]
            for off, base, col, mk in ((-0.12, "Minimum Cost", BLUE, "o"), (0.12, "Fixed Weight", ORANGE, "s")):
                s = sens[(sens.factor == factor) & (sens.comparator == base) & (sens.metric == metric)].sort_values("level")
                x = np.arange(len(s))
                ax.errorbar(x + off, s.mean_difference, yerr=[s.mean_difference - s.ci_low, s.ci_high - s.mean_difference],
                            fmt=mk, color=col, elinewidth=2, capsize=0, markersize=4.5, label=f"vs {base}")
                ax.set_xticks(x); ax.set_xticklabels([str(int(v)) for v in s.level], fontsize=7)
            ax.axhline(0, color="#999999", linewidth=1)
            ax.grid(axis="y", color=GRID, linewidth=0.8); ax.set_axisbelow(True)
            for s_ in ("top", "right"):
                ax.spines[s_].set_visible(False)
            ax.tick_params(colors=INK2, labelsize=7)
            if i == 0:
                ax.set_title(titles[factor], fontsize=8)
            if j == 0:
                ax.set_ylabel("Diff. recovery cost" if metric == "recovery_cost" else "Diff. terminated", fontsize=7.5)
    axes[0, 0].legend(fontsize=6.5, frameon=False)
    fig.text(0.01, 0.005, "Adaptive minus comparator, 95% two-stage bootstrap CI; defaults: restart 2, termination 5, cap 5.",
             fontsize=7, color=INK2)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(F / "paper_fig8_sensitivity.png", dpi=300)
    plt.close(fig)
    print("v2 analysis complete:", {k: K[k] for k in ("F1_significant", "F1_replicated", "F3_replicated",
                                                       "F2_significant", "F4_significant")})


if __name__ == "__main__":
    main()

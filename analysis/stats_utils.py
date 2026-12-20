"""Shared paired-comparison statistics used by every analysis in this repository.

All confirmatory and supplementary comparisons use the same procedure:
  * outcome differences are paired on identical workloads (same n, R, C, seed);
  * differences are averaged over seeds within each configuration, so each
    configuration (workload cluster) is one unit of analysis;
  * Wilcoxon signed-rank test (two-sided, zero_method='wilcox') on the
    configuration-level mean differences;
  * matched-pairs rank-biserial correlation as effect size, signed as
    (proposed - comparator);
  * two-stage (nested) cluster bootstrap for the 95% CI: resample configurations
    with replacement, then resample seeds with replacement independently inside
    each selected configuration;
  * Holm adjustment over the family of comparisons that is stated in the paper.
"""
import numpy as np
from scipy.stats import wilcoxon, rankdata

DEFAULT_SEED = 20261123
DEFAULT_B = 1500


def rank_biserial(diffs):
    nz = np.asarray(diffs, dtype=float)
    nz = nz[nz != 0]
    if nz.size == 0:
        return 0.0
    r = rankdata(np.abs(nz), method="average")
    wplus, wminus = r[nz > 0].sum(), r[nz < 0].sum()
    return float((wplus - wminus) / (wplus + wminus))


def wilcoxon_p(cfg_diffs):
    d = np.asarray(cfg_diffs, dtype=float)
    if np.all(d == 0):
        return np.nan, 1.0
    stat, p = wilcoxon(d, alternative="two-sided", zero_method="wilcox", method="auto")
    return float(stat), float(p)


def two_stage_bootstrap(arrays, rng, B=DEFAULT_B):
    """arrays: list of 1-D arrays of run-level paired differences, one per configuration.
    Returns the bootstrap distribution of the equal-weight mean over configurations.
    RNG consumption order is fixed (configurations, then seeds per selected configuration).
    When all configurations have the same number of seeds a vectorised path is used; it draws
    the same random numbers in the same order and gives bit-identical results (tests/test_stats.py)."""
    k = len(arrays)
    boot = np.empty(B)
    lengths = {len(a) for a in arrays}
    if len(lengths) == 1:
        A = np.vstack(arrays)
        s = A.shape[1]
        for b in range(B):
            sel = rng.integers(0, k, size=k)
            idx = rng.integers(0, s, size=(k, s))
            boot[b] = A[sel[:, None], idx].mean(axis=1).mean()
        return boot
    for b in range(B):
        selected = rng.integers(0, k, size=k)
        vals = []
        for j in selected:
            a = arrays[j]
            vals.append(a[rng.integers(0, len(a), size=len(a))].mean())
        boot[b] = np.mean(vals)
    return boot


def two_stage_bootstrap_loop(arrays, rng, B=DEFAULT_B):
    """Reference (unvectorised) implementation, kept for the equivalence test."""
    k = len(arrays)
    boot = np.empty(B)
    for b in range(B):
        selected = rng.integers(0, k, size=k)
        vals = []
        for j in selected:
            a = arrays[j]
            vals.append(a[rng.integers(0, len(a), size=len(a))].mean())
        boot[b] = np.mean(vals)
    return boot


def holm(pvals):
    p = np.asarray(pvals, dtype=float)
    order = np.argsort(p, kind="mergesort")
    m = len(p)
    adj = np.empty(m)
    running = 0.0
    for k, i in enumerate(order):
        running = max(running, (m - k) * p[i])
        adj[i] = min(1.0, running)
    return adj


def paired_arrays(df, metric, a, b, cfg_cols=("n_processes", "n_resources", "contention"),
                  seed_col="seed", policy_col="policy", allow_unpaired=False):
    """Per-configuration arrays of run-level differences (policy a minus policy b).
    df must contain both policies on identical (configuration, seed) workloads. With allow_unpaired=True
    (used only for the real-DBMS experiment, whose plan excludes runs in which a client thread failed),
    seeds lacking either policy are dropped and configurations left without a pair are skipped."""
    out = []
    keys = []
    for key, g in df.groupby(list(cfg_cols), sort=True):
        w = g.pivot(index=seed_col, columns=policy_col, values=metric).sort_index()
        if a not in w or b not in w:
            if allow_unpaired:
                continue
            raise ValueError(f"missing policy in configuration {key}")
        d = (w[a] - w[b]).to_numpy(dtype=float)
        if np.isnan(d).any():
            if not allow_unpaired:
                raise ValueError(f"unpaired seeds in configuration {key}")
            d = d[~np.isnan(d)]
            if len(d) == 0:
                continue
        out.append(d); keys.append(key)
    return keys, out


def compare(df, metric, a, b, rng, B=DEFAULT_B, **kw):
    keys, arrays = paired_arrays(df, metric, a, b, **kw)
    cfg = np.array([x.mean() for x in arrays])
    stat, p = wilcoxon_p(cfg)
    boot = two_stage_bootstrap(arrays, rng, B)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return dict(mean_difference=float(cfg.mean()), ci_low=float(lo), ci_high=float(hi),
                wilcoxon_stat=stat, p_raw=p, rank_biserial=rank_biserial(cfg),
                n_configs=len(arrays), wins=int((cfg < 0).sum()), losses=int((cfg > 0).sum()))


def tost_paired(cfg_diffs, margin):
    """Two one-sided Wilcoxon signed-rank tests for equivalence of the configuration-level
    mean difference within (-margin, +margin). Returns the larger one-sided p-value."""
    d = np.asarray(cfg_diffs, dtype=float)
    p_lower = wilcoxon(d + margin, alternative="greater", zero_method="wilcox").pvalue
    p_upper = wilcoxon(d - margin, alternative="less", zero_method="wilcox").pvalue
    return float(max(p_lower, p_upper))

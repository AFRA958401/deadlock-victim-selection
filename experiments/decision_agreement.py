"""Post-hoc mechanism analysis (descriptive; not part of the frozen plan's hypothesis tests).

At every victim decision made by Adaptive on the legacy design (seeds 0-29), record which victim
each other rule would have chosen from the same candidate set in the same state, and the adaptive
history weight in use. This explains why Adaptive and Fixed Weight produce nearly identical outcomes.

Usage: python experiments/decision_agreement.py --out results/tables
"""
import argparse, itertools, sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import sim_general as sg  # noqa: E402

OTHERS = ["Fixed Weight", "Minimum Cost", "Lowest Priority", "Minimum History", "Youngest First"]


def one(args):
    n, R, C, seed = args
    orig = sg.choose_victim
    stats = Counter()
    lh = []

    def wrapped(policy, cands, Cv, model=sg.LEGACY, rng=None):
        v = orig(policy, cands, Cv, model, rng)
        stats["decisions"] += 1
        stats["candidates"] += len(cands)
        rho = sum(min(p.victims / model.max_victims, 1) for p in cands) / len(cands)
        lh.append(sg.adaptive_weights()(Cv, rho)[1])
        stats["rho_zero"] += rho == 0
        for o in OTHERS:
            stats[o] += orig(o, cands, Cv, model, rng).pid == v.pid
        return v

    sg.choose_victim = wrapped
    try:
        sg.run("Adaptive", n, R, C, seed)
    finally:
        sg.choose_victim = orig
    return n, R, C, seed, dict(stats), lh


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(ROOT / "results/tables"))
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    jobs = list(itertools.product((20, 50, 100), (3, 5, 8), (0.2, 0.5, 0.8), range(30)))
    with Pool(a.workers) as pool:
        res = pool.map(one, jobs)
    rows = []
    for C in (0.2, 0.5, 0.8, "all"):
        sel = [r for r in res if C == "all" or r[2] == C]
        tot = Counter()
        lhs = []
        for *_, s, lh in sel:
            tot.update(s); lhs += lh
        d = tot["decisions"]
        row = {"contention": C, "decisions": d, "mean_candidates": tot["candidates"] / d,
               "share_rho_zero": tot["rho_zero"] / d, "mean_history_weight": sum(lhs) / len(lhs),
               "min_history_weight": min(lhs), "max_history_weight": max(lhs)}
        row.update({f"agree_{o}": tot[o] / d for o in OTHERS})
        rows.append(row)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "v2_decision_agreement.csv", index=False, float_format="%.6f")
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()

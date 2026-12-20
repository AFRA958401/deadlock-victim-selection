"""Run the v2.0.0 experiments defined in ANALYSIS_PLAN.md.

Usage: python experiments/run_v2.py {e5,e1,e2,e3,e4,e6,all} [--workers N] [--out data/v2]

Each experiment writes data/v2/<exp>/results.csv (one row per run) and results.meta.json
(source hashes, environment, plan hash, command). Outputs are deterministic for a given
source tree; the number of workers does not change them.
"""
import argparse, hashlib, itertools, json, os, platform, sys, time
from datetime import datetime, timezone
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import sim_general as sg  # noqa: E402

LEGACY_CFG = list(itertools.product((20, 50, 100), (3, 5, 8), (0.2, 0.5, 0.8)))
MAIN = ["Adaptive", "Fixed Weight", "Lowest Priority", "Minimum Cost", "Minimum History"]
EXTRA = ["Youngest First", "Random", "Wait-Die", "Wound-Wait"]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_plan():
    rec = json.loads((ROOT / "data/plan_freeze.json").read_text())
    if sha(ROOT / "ANALYSIS_PLAN.md") != rec["sha256"]:
        raise SystemExit("ANALYSIS_PLAN.md differs from the frozen version; refusing to run.")
    return rec


def tuned_policy(out):
    f = Path(out) / "e5" / "selected_weights.json"
    if not f.exists():
        raise SystemExit("Run e5 (weight tuning) first.")
    w = json.loads(f.read_text())["selected"]
    return "W[" + ",".join(f"{x:.1f}" for x in w) + "]"


def _exec(task):
    pol, label, n, R, C, seed, model, tags = task
    r = sg.run(pol, n, R, C, seed, model)
    r["policy"] = label
    r.update(tags)
    return r


def run_tasks(tasks, workers):
    if workers > 1:
        with Pool(workers) as pool:
            return list(pool.imap(_exec, tasks, chunksize=16))
    return [_exec(t) for t in tasks]


def write(out, name, rows, extra_meta):
    d = Path(out) / name
    d.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(d / "results.csv", index=False, lineterminator="\n")
    meta = dict(experiment=name, rows=len(df), csv_sha256=sha(d / "results.csv"),
                sim_general_sha256=sha(ROOT / "src/sim_general.py"),
                run_v2_sha256=sha(Path(__file__)), plan_sha256=sha(ROOT / "ANALYSIS_PLAN.md"),
                python=sys.version.split()[0], numpy=np.__version__, pandas=pd.__version__,
                platform=platform.platform(), command=" ".join(sys.argv),
                created_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), **extra_meta)
    (d / "results.meta.json").write_text(json.dumps(meta, indent=2))
    print(f"[{name}] {len(df)} runs -> {d/'results.csv'}")
    return df


def policies_with_tuned(out):
    t = tuned_policy(out)
    return [(p, p) for p in MAIN + EXTRA] + [(t, "Tuned Weight")]


# ----------------------------------------------------------------------------- experiments
def e5(out, workers):
    grid = [w for w in itertools.product(range(11), repeat=4) if sum(w) == 10]
    model = sg.LEGACY
    tasks = [(f"W[{a/10:.1f},{b/10:.1f},{c/10:.1f},{d/10:.1f}]", f"W[{a/10:.1f},{b/10:.1f},{c/10:.1f},{d/10:.1f}]",
              n, R, C, s, model, {"split": "train"})
             for (a, b, c, d) in grid for n, R, C in LEGACY_CFG for s in range(200, 205)]
    t0 = time.time()
    rows = run_tasks(tasks, workers)
    df = pd.DataFrame(rows)
    agg = df.groupby("policy").agg(recovery_cost=("recovery_cost", "mean"), terminated=("terminated", "mean"),
                                   work_lost=("work_lost", "mean"), runs=("seed", "size")).reset_index()
    agg = agg.sort_values(["recovery_cost", "terminated", "policy"]).reset_index(drop=True)
    agg["rank_train"] = np.arange(1, len(agg) + 1)
    top = agg.head(20).policy.tolist()
    vtasks = [(p, p, n, R, C, s, model, {"split": "validation"}) for p in top + ["Adaptive"]
              for n, R, C in LEGACY_CFG for s in range(205, 210)]
    vdf = pd.DataFrame(run_tasks(vtasks, workers))
    vagg = vdf.groupby("policy").recovery_cost.mean()
    agg["validation_recovery_cost"] = agg.policy.map(vagg)
    ranked = agg.dropna(subset=["validation_recovery_cost"]).sort_values("validation_recovery_cost")
    agg["rank_validation_among_top20"] = agg.policy.map({p: i + 1 for i, p in enumerate(ranked.policy)})
    d = Path(out) / "e5"; d.mkdir(parents=True, exist_ok=True)
    agg.to_csv(d / "grid_train_summary.csv", index=False, lineterminator="\n")
    sel = agg.iloc[0]
    w = [float(x) for x in sel.policy[2:-1].split(",")]
    info = dict(selected=w, selected_policy=sel.policy, train_mean_recovery_cost=float(sel.recovery_cost),
                train_mean_terminated=float(sel.terminated),
                validation_mean_recovery_cost=float(sel.validation_recovery_cost),
                validation_rank_among_top20=int(sel.rank_validation_among_top20),
                adaptive_validation_mean_recovery_cost=float(vagg["Adaptive"]),
                grid_size=len(grid), train_seeds=[200, 204], validation_seeds=[205, 209],
                weight_order=["cost", "history", "priority", "resource"], runtime_s=round(time.time() - t0, 1))
    (d / "selected_weights.json").write_text(json.dumps(info, indent=2))
    vdf.to_csv(d / "validation_runs.csv", index=False, lineterminator="\n")
    print("[e5] selected", info)


def legacy_design(out, workers, name, seeds, model, extra_meta):
    tasks = [(p, lab, n, R, C, s, model, {}) for p, lab in policies_with_tuned(out)
             for n, R, C in LEGACY_CFG for s in seeds]
    return write(out, name, run_tasks(tasks, workers), extra_meta)


def e1(out, workers):
    legacy_design(out, workers, "e1", range(100, 130), sg.with_model(extended_metrics=True),
                  {"model": "legacy", "seeds": [100, 129]})


def e2(out, workers):
    legacy_design(out, workers, "e2", range(0, 30), sg.with_model(restart_queue="back", extended_metrics=True),
                  {"model": "legacy + strict back-of-queue restart", "seeds": [0, 29]})


def e6(out, workers):
    legacy_design(out, workers, "e6", range(0, 30), sg.with_model(extended_metrics=True),
                  {"model": "legacy (published runs, extended metrics)", "seeds": [0, 29]})


def e3(out, workers):
    pols = policies_with_tuned(out)
    variants = list(itertools.product((1, 2, 4), ("window", "poisson", "bursty"), (0.0, 1.0), ("stall", "periodic")))
    tasks = []
    for inst, arr, skew, det in variants:
        m = sg.with_model(instances=inst, arrival=arr, skew=skew, detection=det, restart_queue="back",
                          extended_metrics=True)
        tags = dict(instances=inst, arrival=arr, skew=skew, detection=det, slice="factorial")
        for n, R, C in itertools.product((50, 100), (3, 5), (0.5, 0.8)):
            for s in range(300, 310):
                tasks += [(p, lab, n, R, C, s, m, tags) for p, lab in pols]
    for inst, arr in itertools.product((2, 4), ("window", "poisson")):
        m = sg.with_model(instances=inst, arrival=arr, restart_queue="back", extended_metrics=True)
        tags = dict(instances=inst, arrival=arr, skew=0.0, detection="stall", slice="scale_n200")
        for R, C in itertools.product((5, 8), (0.5, 0.8)):
            for s in range(300, 310):
                tasks += [(p, lab, 200, R, C, s, m, tags) for p, lab in pols]
    write(out, "e3", run_tasks(tasks, workers), {"model": "generalised, strict back-of-queue restart",
                                                 "seeds": [300, 309]})


def e4(out, workers):
    settings = [("restart_penalty", v) for v in (0, 1, 2, 5, 10)] + \
               [("termination_penalty", v) for v in (2, 5, 10, 20)] + [("max_victims", v) for v in (3, 5, 8)]
    tasks = []
    for k, v in settings:
        m = sg.with_model(**{k: v})
        for n, R, C in LEGACY_CFG:
            for s in range(400, 410):
                tasks += [(p, p, n, R, C, s, m, {"factor": k, "level": v}) for p in MAIN]
    write(out, "e4", run_tasks(tasks, workers), {"model": "legacy, one-factor-at-a-time", "seeds": [400, 409]})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exp", choices=["e5", "e1", "e2", "e3", "e4", "e6", "all"])
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--out", default=str(ROOT / "data/v2"))
    a = ap.parse_args()
    check_plan()
    order = ["e5", "e1", "e2", "e6", "e4", "e3"] if a.exp == "all" else [a.exp]
    for e in order:
        t = time.time()
        globals()[e](a.out, a.workers)
        print(f"[{e}] done in {time.time() - t:.0f}s")


if __name__ == "__main__":
    main()

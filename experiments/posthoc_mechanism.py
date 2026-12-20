"""POST-HOC mechanism check (added after the frozen plan's results were seen; descriptive only).

Question: is Wound-Wait's throughput advantage explained by deadlocks persisting under detection-and-
recovery, or by Wound-Wait pre-empting hold-and-wait chains that are not deadlocks? An 'immediate'
detector resolves every deadlock in the tick it forms, removing deadlock persistence entirely.

Design: legacy configurations (27) x seeds 300-309, strict back-of-queue restart,
detection {stall, immediate}, policies Adaptive, Fixed Weight, Minimum Cost, Wound-Wait.

Usage: python experiments/posthoc_mechanism.py --out data/v2
"""
import argparse, itertools, sys
from multiprocessing import Pool
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import sim_general as sg  # noqa: E402


def ex(t):
    pol, n, R, C, s, det = t
    r = sg.run(pol, n, R, C, s, sg.with_model(detection=det, restart_queue="back", extended_metrics=True))
    r["detection"] = det
    return r


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(ROOT / "data/v2")); ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    tasks = list(itertools.product(["Adaptive", "Fixed Weight", "Minimum Cost", "Wound-Wait"],
                                   (20, 50, 100), (3, 5, 8), (0.2, 0.5, 0.8), range(300, 310), ("stall", "immediate")))
    with Pool(a.workers) as p:
        rows = p.map(ex, tasks, chunksize=16)
    d = Path(a.out) / "posthoc_mechanism"; d.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows); df.to_csv(d / "results.csv", index=False, lineterminator="\n")
    s = df.groupby(["detection", "policy"])[["throughput", "completed", "deadlocked_process_ticks",
                                             "measured_blocked_fraction", "work_lost", "recovery_cost",
                                             "terminated", "jain"]].mean()
    (ROOT / "results/tables").mkdir(parents=True, exist_ok=True)
    s.to_csv(ROOT / "results/tables/v2_posthoc_detection_mechanism.csv", float_format="%.6f")
    print(s.round(3).to_string())


if __name__ == "__main__":
    main()

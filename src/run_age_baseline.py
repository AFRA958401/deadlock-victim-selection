"""
run_age_baseline.py - supplementary age-based baseline ("Youngest First", wound-wait style).

Runs the Youngest First policy on the same 27 configurations and the same 30 seeds as the
main experiment (27 x 30 = 810 runs) and writes results_age_baseline.csv.

Usage:  python src/run_age_baseline.py [--outdir DIR] [--workers N]

v2.0.0: added --outdir and --workers. The simulation calls, task order and CSV layout are
unchanged from the version that produced the archived age_baseline dataset.
"""
import argparse, csv, itertools, os, sys
from pathlib import Path
from multiprocessing import Pool

sys.path.insert(0, str(Path(__file__).resolve().parent))
import simulation as sim  # noqa: E402


def task(args):
    n, R, C, seed = args
    row = sim.run("Youngest First", n, R, C, seed)
    row["experiment"], row["horizon"] = "age_baseline", sim.HORIZON
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    a = ap.parse_args()
    jobs = list(itertools.product([20, 50, 100], [3, 5, 8], [0.2, 0.5, 0.8], range(30)))
    with Pool(max(1, a.workers)) as pool:
        rows = pool.map(task, jobs)
    outdir = Path(a.outdir) / "age_baseline"
    outdir.mkdir(parents=True, exist_ok=True)
    output = outdir / "results_age_baseline.csv"
    with output.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(len(rows), "runs written to", output)


if __name__ == "__main__":
    main()

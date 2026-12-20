"""Run the legacy main/supplementary/age designs with sim_general (default Model) and write CSVs
in the same layout as the legacy runners, so tools/check_legacy_regeneration.py can compare bytes."""
import argparse, csv, itertools, sys
from pathlib import Path
from multiprocessing import Pool
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import sim_general as sg  # noqa: E402

CFG = list(itertools.product((20, 50, 100), (3, 5, 8), (0.2, 0.5, 0.8)))

def ex(t):
    mode, pol, n, R, C, s = t
    r = sg.run(pol, n, R, C, s)
    return mode, r

def write(path, rows, extra_front, extra_back):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        keys = list(rows[0].keys())
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--outdir", required=True); ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args(); out = Path(a.outdir)
    tasks = {"main": [("main", p, n, R, C, s) for n, R, C in CFG for s in range(30) for p in sg.POLICIES],
             "supplementary": [("supplementary", p, n, R, C, s) for n, R, C in CFG for s in range(10) for p in sg.SUPPLEMENTARY]}
    with Pool(a.workers) as pool:
        for mode, ts in tasks.items():
            rows = [{"experiment": m, **r, "horizon": sg.HORIZON} for m, r in pool.imap(ex, ts, chunksize=8)]
            write(out / mode / f"results_{mode}.csv", rows, None, None)
        age = pool.map(ex, [("age_baseline", "Youngest First", n, R, C, s) for n, R, C in CFG for s in range(30)])
        rows = [{**r, "experiment": "age_baseline", "horizon": sg.HORIZON} for _, r in age]
        write(out / "age_baseline" / "results_age_baseline.csv", rows, None, None)
    print("written to", out)

if __name__ == "__main__":
    main()

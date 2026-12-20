"""Run the real-DBMS experiment R1 defined in ANALYSIS_PLAN_REALDB.md.

Usage: python realdb/run_matrix.py --out data/realdb/r1_results.csv [--dsn ...] [--resume]
Each run is a separate process (realdb/resolver_bench.py); results are appended to the CSV as they
finish, so an interrupted matrix can be resumed with --resume.
"""
import argparse, csv, hashlib, itertools, json, os, platform, random, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICIES = ["Adaptive", "Fixed Weight", "Minimum Cost", "Lowest Priority", "Minimum History", "Youngest First",
            "Random", "Tuned Weight", "Wait-Die", "Wound-Wait", "PostgreSQL native"]
CONFIGS = list(itertools.product((8, 16, 32), (48, 192), (4, 8)))
SEEDS = (1, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data/realdb/r1_results.csv"))
    ap.add_argument("--dsn", default=os.environ.get("REALDB_DSN", "host=/tmp port=5544 user=postgres dbname=postgres"))
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--duration", type=float, default=12.0)
    ap.add_argument("--warmup", type=float, default=2.0)
    a = ap.parse_args()
    rec = json.loads((ROOT / "data/plan_freeze_realdb.json").read_text())
    if hashlib.sha256((ROOT / "ANALYSIS_PLAN_REALDB.md").read_bytes()).hexdigest() != rec["sha256"]:
        raise SystemExit("ANALYSIS_PLAN_REALDB.md differs from the frozen version; refusing to run.")
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if a.resume and out.exists():
        with open(out, newline="") as f:
            for r in csv.DictReader(f):
                done.add((r["policy"], int(r["clients"]), int(r["hot"]), int(r["k"]), int(r["seed"])))
    rng = random.Random(20261213)
    blocks = [(c, s) for s in SEEDS for c in CONFIGS]
    plan = []
    for (clients, hot, k), seed in blocks:
        order = POLICIES[:]
        rng.shuffle(order)
        plan += [(p, clients, hot, k, seed) for p in order]
    meta = dict(started_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"), python=sys.version.split()[0],
                platform=platform.platform(), cpu_count=os.cpu_count(), runs_planned=len(plan),
                plan_sha256=rec["sha256"], duration_s=a.duration, warmup_s=a.warmup)
    try:
        import psycopg
        with psycopg.connect(a.dsn, autocommit=True) as c:
            meta["server_version"] = c.execute("SHOW server_version").fetchone()[0]
            for g in ("fsync", "synchronous_commit", "shared_buffers", "max_connections"):
                meta[g] = c.execute(f"SHOW {g}").fetchone()[0]
    except Exception as e:
        meta["server_probe_error"] = repr(e)
    (out.with_suffix(".meta.json")).write_text(json.dumps(meta, indent=2))
    writer, fh = None, None
    for i, (p, clients, hot, k, seed) in enumerate(plan, 1):
        if (p, clients, hot, k, seed) in done:
            continue
        cmd = [sys.executable, str(ROOT / "realdb/resolver_bench.py"), "--policy", p, "--clients", str(clients),
               "--hot", str(hot), "--k", str(k), "--seed", str(seed), "--duration", str(a.duration),
               "--warmup", str(a.warmup), "--dsn", a.dsn]
        t = time.time()
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=a.duration + a.warmup + 90)
        try:
            row = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            row = dict(policy=p, clients=clients, hot=hot, k=k, seed=seed, errors=1,
                       first_error=(r.stderr or "no output")[-300:])
        row["run_index"] = i
        if writer is None:
            new = not out.exists() or out.stat().st_size == 0
            fh = open(out, "a", newline="")
            fields = list(row.keys()) if new else next(csv.reader(open(out)))
            writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            if new:
                writer.writeheader()
        writer.writerow(row); fh.flush()
        print(f"[{i}/{len(plan)}] {p:18s} c={clients:2d} hot={hot:3d} k={k} s={seed} "
              f"tput={row.get('throughput', float('nan')):.1f} err={row.get('errors')} ({time.time() - t:.0f}s)", flush=True)
    if fh:
        fh.close()


if __name__ == "__main__":
    main()

"""Check that regenerated legacy datasets are byte-identical to the archived datasets.

Usage: python tools/check_legacy_regeneration.py --archived data/legacy --regenerated data/regenerated/legacy

The v2 simulator returns one extra key, unresolved_deadlocks, which is always zero for the
legacy policies. The check (1) confirms it is zero in every row, (2) drops it, (3) re-serialises
with Python's csv module (CRLF line endings, as in the archive) and (4) compares SHA-256 hashes.
Exit code 0 only if all three datasets match.
"""
import argparse, csv, hashlib, io, sys
from pathlib import Path

FILES = ["main/results_main.csv", "supplementary/results_supplementary.csv",
         "age_baseline/results_age_baseline.csv"]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archived", default="data/legacy")
    ap.add_argument("--regenerated", default="data/regenerated/legacy")
    a = ap.parse_args()
    ok = True
    for f in FILES:
        arch = (Path(a.archived) / f).read_bytes()
        with open(Path(a.regenerated) / f, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        extra = [r.get("unresolved_deadlocks", "0") for r in rows]
        nonzero = sum(x not in ("0", "") for x in extra)
        cols = [c for c in rows[0] if c != "unresolved_deadlocks"]
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r[c] for c in cols})
        regen = buf.getvalue().encode("utf-8")
        match = sha(regen) == sha(arch)
        ok &= match and nonzero == 0
        print(f"{f}: rows={len(rows)} nonzero_unresolved={nonzero} archived={sha(arch)[:16]} "
              f"regenerated={sha(regen)[:16]} -> {'BYTE-IDENTICAL' if match else 'DIFFERENT'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

"""Regenerate the archived v1 (pre-correction) Path A sensitivity dataset with the archived
pre-correction simulator, to show those outputs remain traceable to source.

Usage: python reproduce_v1_precorrection.py --out /tmp/v1_check.csv
Then compare with results_v1_precorrection/sensitivity_bounded_patha_2026-11-27.csv.
"""
import argparse, importlib.util, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("extended_simulator", HERE / "extended_simulator_v0_precorrection.py")
mod = importlib.util.module_from_spec(spec)
sys.modules["extended_simulator"] = mod          # run_clustered_sensitivity imports this name
spec.loader.exec_module(mod)
sys.path.insert(0, str(HERE))
import run_clustered_sensitivity as rcs  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.argv = ["run_clustered_sensitivity.py", "--seeds", "3", "--horizon", "300", "--jobs", "45", "--boot", "1000",
                "--out", a.out, "--stats", str(Path(a.out).with_suffix(".stats.csv"))]
    rcs.main()

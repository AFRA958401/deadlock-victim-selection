# Path A extension (exploratory, not part of the paper's reported results)

Path A is a bounded-victimisation variant explored separately from the paper. It uses its own
simulator (`extended_simulator.py`), which is different from `src/simulation.py`.

## Files
* `extended_simulator.py`: corrected simulator (SHA-256 of LF file b7c6edf2...). It contains the
  2026-12-05 corrections described in `CORRECTIONS_2026-12-05.md`.
* `extended_simulator_v0_precorrection.py`: the pre-correction simulator (as on GitHub, 723b1ba7...),
  kept so that the archived v1 outputs remain traceable.
* `results_v1_precorrection/`: v1 outputs (3,024-run sensitivity grid and earlier pilots).
  `python reproduce_v1_precorrection.py --out /tmp/v1.csv` regenerates the grid byte-for-byte
  (SHA-256 57e9dc51...) from the pre-correction simulator.
* `results_corrected/`: the same grid regenerated with the corrected simulator
  (`python reproduce_sensitivity_all.py --prefix sensitivity_bounded_patha_corrected`, then move the
  three output files here). Compared with v1, 32 of 3,024 runs change (29 in `path-a-bounded`) and
  the policy ranking by mean wasted work is unchanged.
* `postgres_integration/`: Docker-based PostgreSQL deadlock harness (engine detection only; it does
  not run any victim-selection policy from this project and was not re-run for v2.0.0).

Tests: `python -m unittest discover -s tests -t .` from this folder (39 tests).

## Known issues
* In the 3,024-run grid three comparison policies are behaviourally identical to others in every
  run: `innodb-inspired` and `small-case-oracle` equal `minimum-cost`, and `sqlserver-inspired`
  equals `wound-wait-proxy`. They must not be reported as independent baselines.
* The `wait-die-proxy` and `wound-wait-proxy` rules here are proxies. Faithful timestamp
  implementations of Wait-Die and Wound-Wait are in `src/sim_general.py`.
* No result in this folder is confirmatory; Path A is not presented as a validated contribution.

# Changelog

## v2.1.0 (2026-12-13)

### Real-DBMS experiment R1 (methodology component M6)
* `realdb/resolver_bench.py`: closed-loop New-Order-style stock-update workload on PostgreSQL 16 with an
  external deadlock resolver (pg_blocking_pids polling every 10 ms, Tarjan SCC, pg_cancel_backend) that
  calls `src/sim_general.choose_victim`, the simulator's own victim-selection code. Wait-Die and Wound-Wait
  are applied to every observed wait; PostgreSQL's built-in detector is the native baseline.
* `ANALYSIS_PLAN_REALDB.md`, frozen (hash in `data/plan_freeze_realdb.json`) before any R1 run;
  `realdb/run_matrix.py` runs the 264-run design in randomised blocks and refuses to run if the plan changed.
* `analysis/realdb_analysis.py`: family R (Holm over 50), equivalence of Adaptive and Fixed Weight throughput,
  decision agreement, `results/figures/paper_fig_realdb.png`, `results/key_numbers_realdb.json`.
* `realdb/docker-compose.yml` and `realdb/README.md` for repeating R1 on other hardware.
* `tests/test_realdb_components.py`: cycle finder and transaction adapter tests (no server needed).
* Results: 264 runs, 7 excluded under the plan's rule for failed client threads
  (see `realdb/README.md`, known issue); 10 of 50 comparisons significant; including the
  excluded runs changes no test decision.

### Paper and package
* The paper is now a methodology paper; `analysis/methodology_figure.py` draws its Figure 1.
* `reproduce_all.py` also draws the methodology figure and rebuilds the R1 tables and figure from the stored
  run data. README reorganised around the seven methodology components; `psycopg` added (harness only).

## v2.0.0 (2026-12-13)

### Provenance and packaging
* Verified that `src/simulation.py` regenerates all three legacy datasets byte-for-byte (after removing the
  later-added `unresolved_deadlocks` column, which is zero in every legacy run).
* Fixed `.gitattributes`: v1 used `* text=auto`, which rewrote the line endings of every CSV on GitHub so
  none matched its published SHA-256. Source files are now LF and data files byte-exact.
* Reorganised into `src/`, `analysis/`, `experiments/`, `tests/`, `tools/`, `data/`, `results/`.
  The previous package is kept unmodified in `archive/`.
* One-command reproduction (`reproduce_all.py`), pinned requirements, checksum list and verifier.
* Path A extension moved to `extension_path_a/`, with the corrected simulator, the pre-correction simulator
  (whose archived outputs it reproduces byte-for-byte) and outputs regenerated with the corrected simulator.

### Validation (Stage 2)
* New test suite: hand-traced scenarios with documented expected values, an exhaustive-search detection oracle
  and an SCC cycle oracle on 4,000 random states each, per-tick invariants (resource conservation, state
  consistency, no permanent stall) over complete runs, equivalence and statistics tests.
* Found and documented a restart-ordering property of the legacy model: a restarted victim receives
  wait_since = current tick and ties are broken by pid, so it can re-acquire the unit it released before a
  cycle partner that blocked in the same tick. Measured at 4.1-9.2 per 100 victim events; correcting it
  (`restart_queue="back"`) lowers recovery cost by 1.3-4.3% and changes no conclusion.

### Algorithm specification (Stage 3)
* `docs/ALGORITHM_SPECIFICATION.md`: every factor, normaliser, edge case; lemma that the candidate set is
  non-empty; observation that the default clip never binds and that Adaptive equals Fixed Weight whenever
  C + rho = 0.5; per-process victimisation bound and what is not guaranteed.

### Experiments and statistics (Stages 4-5)
* `src/sim_general.py` with unit counts, Poisson and bursty arrivals, hotspot skew, periodic and immediate
  detection, measured contention and fairness metrics, Random and faithful timestamp Wait-Die/Wound-Wait.
* Frozen analysis plan; experiments E1 (confirmatory replication), E2 (restart semantics), E3 (288 extended
  clusters plus an n = 200 slice), E4 (penalty and cap sensitivity), E5 (train-only weight tuning), E6
  (fairness of the published runs), plus a labelled post-hoc mechanism check.
* Table 6 now uses the same nested two-stage bootstrap as Table 3, as the paper states (v1 resampled one
  shared set of seed indices across configurations). Its confidence intervals change slightly; its tests,
  Holm p-values and effect sizes do not.
* The bootstrap is vectorised; results are bit-identical to the loop version (tested).

### Manuscript corrections
* Section 4.2: work lost at high C is 164.71 (91.32 is the medium-C value).
* Section 3.7 and the data-availability statement now report the verified regeneration and LF hashes.

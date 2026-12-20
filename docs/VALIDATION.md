# Simulator validation summary (Stage 2)

Run with `python -m unittest discover -s tests` (43 tests, about 30 s; the 3 real-DBMS component tests need psycopg and are skipped without it).

| Test file | What it checks |
|---|---|
| `test_legacy_simulator.py` (21) | Workload ranges and determinism; detection on hand-built states (cycle, free unit, multi-unit request, reduction order, deadlocked-but-not-on-cycle, empty-handed process, 3-ring); hand-computed scores and victims for every policy, the adaptive weight formula and clipping, the switch to the termination penalty, ablation renormalisation, tie-breaking; a complete hand-traced two-process run; accounting identities on a sample of the design |
| `test_oracle.py` (2) | Detection versus an exhaustive search over all process orderings, and cycle membership versus strongly connected components (scipy), on 4,000 random multi-unit states, for both simulators; candidate set non-empty whenever a deadlock exists |
| `test_invariants.py` (2) | In every tick of complete runs over all 27 legacy configurations (6 policies x 2 seeds) and 8 extended models (5 policies): unit conservation, valid holdings per state, victim-cap and termination consistency, no permanent stall, work bounded by plan |
| `test_sim_general.py` (11) | Equivalence with the legacy simulator; extended metrics do not change outcomes; hand traces for back-of-queue restart, the legacy re-grant, a victim cap of 1, Wait-Die and Wound-Wait; prevention schemes never deadlock, keep timestamps on restart and only wait in the permitted direction; arrival, skew and unit-count options; partial-deadlock detection by running detectors |
| `test_stats.py` (4) | Vectorised bootstrap bit-identical to the loop; Holm; rank-biserial; equivalence test |
| `test_realdb_components.py` (3) | Real-DBMS harness without a server: Tarjan cycle finder against reachability on 300 random graphs; the transaction adapter gives the same victim as the simulator's process objects for every score-based policy on 500 random candidate sets |

Full-design checks outside the unit tests: `tools/check_legacy_regeneration.py` (byte identity of all
6,750 legacy records with both simulators) and E6 (`e6_matches_published_runs` in `results/key_numbers.json`).

Finding: the legacy restart rule can re-grant a victim the unit it released ahead of a cycle partner that
blocked in the same tick (see `docs/ALGORITHM_SPECIFICATION.md` section 5 and experiment E2).

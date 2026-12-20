# Evaluating deadlock victim-selection policies: code and data (v2.1.0)

Reproducibility package for the paper *A Validation-Anchored Methodology for Evaluating Deadlock
Victim-Selection Policies: Simulation and PostgreSQL Case Study* (Fatima, Rehan, Ali; UMT).
Every simulation dataset, table and figure in the paper is regenerated from source by one command; the
PostgreSQL experiment is repeated with one more command against a PostgreSQL 16 server.

## Quick start
```bash
python -m pip install -r requirements.txt     # Python 3.13; exact versions pinned
python reproduce_all.py --quick                # ~3 min: tests, legacy regeneration, all tables and figures from stored data
python reproduce_all.py                        # ~15 min on 2 cores: also re-runs every simulation experiment
python realdb/run_matrix.py --out my_r1.csv    # ~80 min: the PostgreSQL experiment (needs a server; see realdb/README.md)
```
`reproduce_all.py` exits non-zero if any test fails, if a regenerated initial dataset is not
byte-identical to the archived file, or if a regenerated experiment dataset differs from the stored one.

## The methodology and where each component lives
| Component | Files |
|---|---|
| M1 Specify | `docs/ALGORITHM_SPECIFICATION.md`; hand-computed score tests in `tests/test_legacy_simulator.py` |
| M2 Anchor | `src/sim_general.py` (byte-identical to `src/simulation.py` at defaults); `tools/check_legacy_regeneration.py` |
| M3 Validate | `tests/` (43 tests: hand traces, exhaustive-search and SCC oracles, per-tick invariants, statistics, harness components); `docs/VALIDATION.md` |
| M4 Freeze and test | `ANALYSIS_PLAN.md`, `ANALYSIS_PLAN_REALDB.md`, `data/plan_freeze*.json`; `analysis/stats_utils.py` |
| M5 Explain | `experiments/decision_agreement.py`, `experiments/posthoc_mechanism.py`, experiments E2, E4, E5 in `experiments/run_v2.py` |
| M6 Transfer | `realdb/` (resolver, run matrix, Docker set-up); `analysis/realdb_analysis.py`; `data/realdb/` |
| M7 Release | `reproduce_all.py`, `requirements.txt`, `Dockerfile`, `SHA256SUMS.txt`, `tools/verify_checksums.py`, `.gitattributes` |

## What is in the package
| Path | Contents |
|---|---|
| `src/simulation.py` | Frozen base simulator that produced the initial experiment I0 (SHA-256 of the LF file `08907d0b...`) |
| `src/sim_general.py` | Generalised simulator; byte-identical to the base simulator at default settings; adds unit counts, arrival patterns, skew, detection triggers, strict back-of-queue restart, Random, Wait-Die and Wound-Wait |
| `src/experiment_runner.py`, `src/run_age_baseline.py` | Drivers of the initial experiment |
| `data/legacy/` | Archived run-level data of I0 (4,050 main, 1,890 supplementary, 810 age-heuristic runs), original bytes |
| `data/v2/` | Experiments E1-E6 and the post-hoc check P1, with metadata |
| `data/realdb/` | PostgreSQL experiment R1 (264 runs) with metadata |
| `experiments/`, `analysis/` | Experiment drivers; shared statistics, every table and figure of the paper |
| `realdb/` | Real-DBMS harness: external deadlock resolver that calls the simulator's own victim-selection code |
| `results/` | Generated tables (CSV), figures (PNG), `key_numbers.json` and `key_numbers_realdb.json` (numbers quoted in the paper) |
| `docs/` | Algorithm specification, validation summary, provenance record |
| `extension_path_a/` | An earlier exploratory extension, not used in the paper, kept with its corrected and pre-correction simulators |
| `archive/` | The previous (v1) package, unmodified, for provenance |

## Where each table and figure of the paper comes from
| Paper | File(s) in `results/` |
|---|---|
| Figure 1 | `figures/paper_fig1_methodology.png` (`analysis/methodology_figure.py`) |
| Figure 3 | `figures/paper_fig4_recovery_cost_forest.png` |
| Figure 4 | `figures/paper_fig5_heterogeneity_extended.png` |
| Figure 5 | `figures/paper_fig6_detection_vs_prevention.png` |
| Figure 6 | `figures/paper_fig8_sensitivity.png` |
| Figure 7 | `figures/paper_fig_realdb.png` |
| Table 5 | `tables/table3_paired_comparisons.csv`, `tables/v2_e1_F1_confirmatory.csv`, `tables/v2_e2_F3_back_of_queue.csv` |
| Table 6 | `tables/v2_decision_agreement.csv` |
| Table 7 | `tables/v2_e3_F4_extended.csv`, `tables/v2_e3_best_policy_counts.csv` |
| Table 8 | `tables/realdb_policy_means.csv`, `tables/realdb_familyR.csv` |
| Tables A1-A6 | `tables/table1_main_means.csv` to `tables/table6_age_baseline.csv` |
| Table A7 | `tables/v2_e6_fairness.csv` |
| Numbers in the text | `key_numbers.json`, `key_numbers_realdb.json` and the tables above |

## Provenance in one paragraph
The simulator file that originally generated the initial datasets (recorded hash `67286929...`) was not
recovered. Regenerating the datasets with `src/simulation.py` reproduces all 6,750 records exactly; after
dropping one later-added column that is zero in every run, the three files are byte-identical to the
archive (`tools/check_legacy_regeneration.py`). Details: `docs/PROVENANCE.md`.

## Main findings of the case study (details in the paper and `results/`)
* Validation found a restart-ordering artefact in the simulator (4.1-9.2 per 100 victim events; correcting it
  changes no conclusion) and a bootstrap that differed from its description (replaced; no test changed).
* All seven Holm-significant findings of the initial experiment replicate on fresh seeds and under corrected
  restart ordering; Adaptive's recovery-cost advantage over Minimum Cost, not significant initially, is confirmed
  (-12.21 units, Holm p = 0.0028).
* Adaptive and Fixed Weight choose the same victim in 81% of decisions and are equivalent within the
  pre-specified margin; this follows from the formula (the adaptive history weight stays between 0.24 and 0.52, close to the fixed 0.30).
* Across 288 extended clusters Adaptive has lower recovery cost than every single-factor rule, Random and the
  tuned weights, but it is the cheapest recovery rule in only 24% of clusters; its advantage depends on unit
  counts, the detector and the cost parameters.
* Detection timing and prevention matter more than the victim rule: Wound-Wait completes 24-28% more processes
  than any recovery policy in the initial configurations, and an immediate detector closes about a third of the gap.
* PostgreSQL 16 (264 runs, same policy code): Adaptive and Fixed Weight agree on 87% of
  victims and their throughputs are equivalent within 5% (TOST p = 0.017); Wound-Wait's advantage under heavy
  contention is consistent in direction but not statistically significant (the simulation remains the main
  evidence for it); and Minimum Cost has higher throughput than Adaptive (-7.6 commits/s, Holm
  p = 0.042) because throughput does not penalise terminated transactions.

## Limits
Simulation workloads are synthetic; the PostgreSQL workload is a New-Order-style stock-update mix (not
TPC-C) on one engine, one small machine and relaxed durability, and the external resolver adds polling
overhead that an in-engine implementation would not; no starvation-freedom proof; recovery cost charges every
abort a fixed restart penalty, which makes cross-paradigm cost comparisons unfair to prevention schemes; the
Docker files were not built in the authors' environment.

## Releasing v2.1.0 (maintainers)
1. Replace the repository contents with this folder (keep `.gitattributes` first so line endings are preserved),
   commit, and tag `v2.1.0`.
2. Check on a fresh clone: `python tools/check_legacy_regeneration.py --regenerated data/legacy` must report
   BYTE-IDENTICAL for all three files, and `python tools/verify_checksums.py` must report all match.
3. Create the Zenodo release for the tag, then add its DOI to `CITATION.cff` and to the paper.

License: MIT (see `LICENSE`). Cite with `CITATION.cff`.

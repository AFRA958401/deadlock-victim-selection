# Provenance record (Stage 1)

| Item | Finding |
|---|---|
| Archived legacy CSVs (`data/legacy`) | Original bytes; SHA-256 equal to the metadata: main `4a933b1f...`, supplementary `416a25cc...`, age baseline `f99a7a70...` |
| Simulator recorded in metadata | `67286929...`; not present in the v1 package or in any of the 36 Python file versions in the public GitHub history (first commit 2026-11-28, after the 2026-11-23 runs) |
| Current simulator | `src/simulation.py`, SHA-256 of the LF file `08907d0b...` (identical to the GitHub file). The v1 paper quoted `646e44fb...`, the hash of a Windows copy with CRLF line endings |
| Output-level regeneration | All 4,050 + 1,890 + 810 records reproduced exactly with Python 3.13.18 / NumPy 2.5.3 (originals: 3.13.5 / 2.3.5); byte-identical after dropping the later-added `unresolved_deadlocks` column (zero in every legacy run). Also byte-identical via `src/sim_general.py` |
| GitHub CSV copies (v1 repository) | Line endings rewritten by `* text=auto`; content identical but hashes did not match the metadata. Fixed by the v2 `.gitattributes` |
| Path A v1 sensitivity grid | Reproduced byte-for-byte (`57e9dc51...`) by the pre-correction simulator (`723b1ba7...`, as on GitHub); the corrected simulator changes 32 of 3,024 runs |
| v1 analysis | Tables 3-5 regenerate exactly; Table 6 bootstrap differed from the stated procedure (fixed in v2) |
| Zenodo DOI in the v1 paper | Could not be resolved from the validation environment; must be checked by the authors |

This is a regeneration by the authors' tooling from the released source, not an independent third-party
reproduction.

## Real-DBMS experiment R1 (v2.1.0)
| Item | Finding |
|---|---|
| Plan | `ANALYSIS_PLAN_REALDB.md` frozen 2026-12-13 10:22:56 UTC (SHA-256 `b633eba5...`), before the first R1 run (10:23:03 UTC, `data/realdb/r1_results.meta.json`) |
| Harness | `realdb/resolver_bench.py` (SHA-256 `7780faee...`), unchanged during the run; server PostgreSQL 16.15 on the 2-vCPU validation machine |
| Data | `data/realdb/r1_results.csv` (SHA-256 `c15d1761...`), all 264 planned runs; 7 runs flagged with client errors and excluded as the plan states |
| Reproducibility | Timing-dependent: a re-run gives different absolute numbers; the paired policy comparisons are what the paper reports. Tables and figure are rebuilt from the stored data by `analysis/realdb_analysis.py` |

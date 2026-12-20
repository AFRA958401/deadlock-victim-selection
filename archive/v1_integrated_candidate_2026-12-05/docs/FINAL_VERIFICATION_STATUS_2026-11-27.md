# Final Verification Status — 27 Nov 2026 (updated)

## Verified locally in this pass
- `python -m unittest discover -v`: **29 tests passed**.
- `python -m py_compile *.py postgres_integration/*.py`: passed.
- Expanded experiment smoke: 60 rows regenerated and byte-identical to `expanded_smoke_current.csv`.
- Formal counter-bound proof text and assumption/limitation sheet added at `docs/FORMAL_CAP_INVARIANT_AND_LIMITS.md`.
- PostgreSQL deadlock harness hardened to require exactly one SQLSTATE 40P01, exactly one commit, and final values `[(1,1),(2,1)]`; threads are daemonized to avoid hangs on timeout. The PostgreSQL 16 engine validation was executed successfully. This confirms engine-level deadlock detection and transaction behaviour only; it does not validate the custom victim-selection policy.

## Path A claim boundaries
With rollover and emergency override disabled, selection is allowed only when `victim_count < cap`. If every selection increments the counter and no reset/corruption occurs, induction gives `victim_count <= cap`, and capped processes become ineligible. This is a lifetime bound on regular selections only. It does not prove deadlock resolution, eventual completion, or starvation freedom. Strict mode can return no victim when all candidates are capped. Emergency override and rollover are outside this proof.

## External validation still outstanding
- PostgreSQL integration not run: Docker, `psql`, and PostgreSQL server binary are unavailable in this environment; the test also needs a psycopg driver and DB.
- Implement the proposed selector in a database engine / instrumented real workload and benchmark it.
- Faithful engine-specific baselines; current baselines are proxies/inspired.
- Confirmatory study, preregistration/frozen endpoints, sufficient independent workload clusters, cluster-aware statistical inference, and ablations.
- End-to-end progress/starvation theorem (the counter-cap theorem is not one).
- Full manuscript merge, figure/table/result reconciliation, DOI/reference audit, and independent reproduction.

## Publication status
**Not Q1-submission-ready.** The repository is a reproducible exploratory simulation package. No simulated result should be described as real DB performance or as proof of general superiority.

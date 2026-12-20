# Supervisor feedback action tracker — 2026-11-27

| Item | Status |
|---|---|
| Wait graph includes running holders | Implemented; test |
| Cycle lengths validated and pattern generated | Implemented; test |
| Timeout at t=0 | Fixed; test |
| Unfinished jobs counted in latency | Included in censored proxy; proper survival method pending |
| Path A regular cap | Implemented |
| Emergency fallback | Explicit, separately counted; not covered by cap |
| Hidden termination at five | Removed; termination configurable, default off |
| Oracle | Single-victim cycle-breaker search with explicit heuristic fallback; independent validation pending |
| Paired statistical utilities | Added; not yet used for confirmatory results |
| Training/validation/test split | Pending |
| Confirmatory grid and analysis | Pending |
| Faithful baselines | Pending |
| PostgreSQL/InnoDB/TPC-C/KV validation | Pending |
| Manuscript consistency | Pending merge/revision |
| DOI/reference audit | Pending |

**Overall:** code/test fixes are verified, but research evidence and Q1 readiness remain incomplete.

# Bugfix and verification report — 2026-11-27

## Changes made
- Fixed timeout checks for wait-start time 0.
- Graph edges account for currently allocated resource holders, including running jobs.
- Validate cycle length and generate the configured ring-request pattern.
- Censored/unfinished jobs are included in the descriptive latency proxy; metric renamed to `p99_latency_censored_proxy` and censoring fraction is reported. This is not a survival-analysis estimate.
- Removed implicit termination at five victimizations. Termination now requires explicit `max_victimisations`; default is None.
- Path A regular cap and emergency fallback are distinct. Emergency selection is separately counted and can be disabled. No reset of victim counts is the default.
- Small-case oracle now searches for a single candidate whose removal breaks all current cycles; if none exists or the candidate set is too large, it explicitly falls back to minimum-cost heuristic.
- Added paired-bootstrap CI, paired sign-flip test and Holm correction helpers.
- Updated docs and generated checksums.

## Verification
`python -m unittest discover -v`: **24 tests passed**.
Two current smoke runs produced 60 rows each and matched byte-for-byte.

## Limits
These are software-level tests and synthetic smoke runs. They do not validate scientific performance, prove starvation freedom, establish a 10% gain, or substitute for real-engine testing. Emergency fallback can exceed the configured regular-selection cap and is reported separately.

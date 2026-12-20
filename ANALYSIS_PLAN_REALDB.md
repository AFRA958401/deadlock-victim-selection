# Analysis plan addendum: real-DBMS experiment R1 (PostgreSQL)

Status: written and frozen after pilot runs used only to check that every policy runs (pilot data are
not analysed) and before any R1 run. SHA-256 and time are recorded in `data/plan_freeze_realdb.json`;
`realdb/run_matrix.py` refuses to run if this file has changed.

## System and workload
PostgreSQL 16 on Linux (the validation machine: 2 vCPU, 7 GB RAM; durability settings fsync = off,
synchronous_commit = off, recorded in the run metadata). Workload and policy implementation as documented
in `realdb/resolver_bench.py`: closed-loop clients run New-Order-style transactions that update k distinct
rows of a hot table in random order, with a 1-5 ms computation step after each update. External
resolver poll interval and native deadlock_timeout: 10 ms. Measurement window 12 s after a 2 s warm-up.

## Design
Clients {8, 16, 32} x hot rows {48, 192} x rows per transaction k {4, 8} = 12 configurations, seeds {1, 2},
11 policies: Adaptive, Fixed Weight, Minimum Cost, Lowest Priority, Minimum History, Youngest First,
Random, Tuned Weight (the E5 vector), Wait-Die, Wound-Wait, PostgreSQL native. Runs are executed in
blocks of one (configuration, seed); the order of the 11 policies is randomised within each block
(seed 20261213) so that slow drift of the machine affects all policies alike.

## Endpoints and tests
* Primary: throughput (committed transactions per second).
* Secondary: p95 latency of committed transactions, aborts per 1,000 commits, terminated transactions,
  work lost (ms).
* Unit of analysis: configuration (12); the two seeds are averaged within a configuration. Wilcoxon
  signed-rank test (two-sided), rank-biserial effect size, two-stage bootstrap 95% CI (configurations,
  then seeds; B = 1,500; seed 20261123), exactly as in `analysis/stats_utils.py`.
* Family R (Holm over 50): Adaptive vs each of the 10 other policies on the 5 endpoints.
* Equivalence (descriptive check of the simulation finding): relative throughput difference of Adaptive
  and Fixed Weight within +/-5% per configuration, two one-sided Wilcoxon tests.
* Descriptive: share of Adaptive decisions in which Fixed Weight and Minimum Cost would have chosen the
  same victim; measured blocked fraction per configuration.

## Reporting rules
All R1 runs are reported. Runs with client errors are reported and excluded only if a client thread
failed; the count is stated. No claim about other DBMSs, TPC-C compliance or production performance.

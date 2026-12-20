# Real-DBMS experiment (PostgreSQL)

`resolver_bench.py` runs one policy on a real PostgreSQL server; `run_matrix.py` runs the frozen design
of `ANALYSIS_PLAN_REALDB.md` (264 runs, about 80 minutes); `analysis/realdb_analysis.py` produces the
tables and figure. The victim choice calls `src/sim_general.choose_victim`, the same code used by the
simulator.

The included results (`data/realdb/r1_results.csv`) were produced on a 2-vCPU Linux machine with
PostgreSQL 16.15. To repeat them on your own machine, use `docker-compose.yml` (instructions inside).
Absolute throughput depends on the hardware; the paired policy comparisons are what the paper reports.

How deadlocks are handled: for all policies except "PostgreSQL native", each session sets
deadlock_timeout = 60 s so the server's own detector does not act; an external resolver polls
pg_blocking_pids every 10 ms, finds wait-for cycles and cancels the chosen victim with
pg_cancel_backend. "PostgreSQL native" uses the server's detector with deadlock_timeout = 10 ms.
The workload is New-Order-style stock updates, not a compliant TPC-C implementation.

Known issue (kept as run, so that the code matches the data): a cancel can arrive while a client is
executing ROLLBACK after an earlier cancel or wound. psycopg then raises `QueryCanceled` outside the retry
block and that client thread stops for the rest of the run. This happened only under Wait-Die, which sends
by far the most cancels. Such runs are flagged (`errors` > 0, `first_error`) and, as the frozen plan states,
excluded from the analysis; `analysis/realdb_analysis.py` also reports family R with them included
(`results/tables/realdb_familyR_including_error_runs.csv`). A future version should wrap the rollback in
its own retry.

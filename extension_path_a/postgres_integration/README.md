# PostgreSQL engine deadlock check (integration harness)

**Not run in the authoring environment:** Docker/Podman, `psql`/PostgreSQL server and Python psycopg driver were not available. This harness is a reproducible engine smoke test, not evidence of a completed experiment and not a test of the proposed victim selector.

Run on a machine with Docker Compose:

```bash
docker compose up -d --wait
python -m pip install 'psycopg[binary]'
psql 'host=localhost port=55432 dbname=deadlock_lab user=deadlock_lab password=deadlock_lab_pw' -f setup.sql
python trigger_deadlock.py
```
Expected: one concurrent transaction commits and the other receives PostgreSQL SQLSTATE `40P01` (deadlock detected). The final values should reflect only the committed transaction. The harness exits non-zero if no deadlock error or if both workers hang.

For research-grade policy validation, this harness is insufficient: implement the selector inside an engine or instrument a DB workload; run multiple repetitions, controlled workloads, and collect throughput, latency distributions, abort/retry counts, CPU, and overhead.

## Repeated engine check (100 runs)

After `setup.sql` is applied, run:

```bash
python repeated_deadlock_benchmark.py --rounds 100 --csv pg_deadlock_runs.csv
```

Each round resets the two-row probe, creates two competing transactions with opposite lock order, requires exactly one SQLSTATE `40P01`, requires one commit, and verifies the final row state. It logs winner/victim and elapsed time per worker. This remains infrastructure-only; it cannot be used as evidence about the proposed policy's effectiveness. Do not execute against a production database.

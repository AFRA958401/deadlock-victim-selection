# PostgreSQL 16 Engine Validation — Executed

## Status
Executed successfully using Docker Compose and PostgreSQL 16. This replaces the earlier not-executed runbook status.

## Verified results
- PostgreSQL 16 container started successfully and reported healthy.
- Host port mapping: 55432 to container port 5432.
- Manual two-session deadlock test produced PostgreSQL SQLSTATE 40P01.
- The trigger test using psycopg confirmed transaction A aborted, transaction B committed, and expected final rows (1,1) and (2,1).
- The repeated deadlock benchmark was executed for 100 rounds. Output: postgres_integration/pg_deadlock_runs.csv.

## Scope and limitations
This validates PostgreSQL engine deadlock detection, transaction rollback, and commit behaviour only. The proposed custom OS victim-selection policy has NOT been integrated into PostgreSQL. This does not establish policy-level performance, superiority, or production validity.

## Reproducibility note
The recorded validation confirms the tests described above were executed. Detailed server logs, exact transaction timings, and controlled paired workload comparisons should be retained or collected separately before making broader performance claims.

## 100-round benchmark summary
- Total recorded rounds: 100.
- Transaction B was selected as victim in 57 rounds; transaction A in 43 rounds.
- Transaction A was the winner in 57 rounds; transaction B in 43 rounds.
- PostgreSQL SQLSTATE 40P01 was recorded in all 100 rounds.
- Expected final rows [(1, 1), (2, 1)] were verified in all 100 rounds.
- Missing values in the checked benchmark fields: 0.
- These observations validate the PostgreSQL engine test harness only; they do not evaluate the proposed custom victim-selection policy.

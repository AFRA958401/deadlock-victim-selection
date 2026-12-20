# Manuscript revision plan based on supervisor feedback

Keep the approved topic: OS deadlock recovery / victim selection. Keep the original Adaptive Four-Factor policy and its existing data as the legacy baseline; do not overwrite historical outputs.

## Proposed revised contribution (conditional on evidence)
A bounded-victimisation recovery policy that uses an explicit hard selection cap and runtime-observed contention, with a workload-trained score evaluated on unseen workloads. The cap gives a provable upper bound on victim selections per process; it does not imply starvation freedom or successful recovery.

## Required experiment plan
1. Freeze one/two primary outcomes (candidate: wasted work and p99 completion latency including unfinished jobs) and the smallest practically meaningful gain before confirmatory runs.
2. Split workloads/seeds into train, validation, held-out test. Tune weights only on train; choose configurations on validation; report held-out test once.
3. Compare legacy Adaptive, fixed weights, random victim, cost-only, priority-only, history-only, Path A, timestamp rules, engine-inspired rules, [5] if reproducibly implementable, and an exact small-case oracle.
4. Test immediate, periodic, and timeout detection under matched workloads; continuous arrivals, load sweep, resource-instance sweep, cycle-size sweep, concurrent deadlocks.
5. Report wasted work, throughput, p99 with unfinished jobs, max wait, high-priority completion/latency, victim count, unresolved deadlocks, and recovery overhead.
6. Use paired effect sizes and confidence intervals; adjust multiple comparisons; perform ablations/sensitivity for cap, penalties, and score weights.
7. Validate on PostgreSQL or InnoDB and TPC-C / skewed key-value workloads before making real-system claims. Label simulation-only evidence clearly.

## Paper structure edits
- Introduction: shorten background; state the exact gap and conditional contribution on page 1.
- Literature review: cut to roughly one-third; retain only closely related prevention/detection, recovery selection, fairness, deployed rules, and the closest weighted-policy prior.
- Avoid repeated comparison tables; use one final comparison table.
- Replace novelty claims with a narrow, evidence-based statement; cite the closest weighted-selection method and do not claim first use of weights/history.
- Results and abstract must be rewritten only after confirmatory results exist; retain null/mixed findings.

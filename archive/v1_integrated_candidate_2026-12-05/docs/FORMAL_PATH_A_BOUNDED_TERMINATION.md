# Path A bounded-termination variant: invariant and conditional progress argument

## Definition
Let C >= 1 be the configured integer victimization cap. For every process p, let V_p be its lifetime victimization count. The `path-a-bounded` selector admits p only when V_p < C. Every victim selection increments V_p exactly once. When V_p reaches C, the simulator marks p terminated and releases all resources held by p. Terminated processes are not candidates for later victim selection.

## Theorem 1 — per-process victimization bound
For every process p, V_p <= C throughout a run of `path-a-bounded`.

**Proof (induction over victim events).** Initially V_p=0. At a victim event, the selector can choose p only if V_p<C. The event increments V_p by one, so the updated value is at most C. If it equals C, p is terminated and cannot be selected again. All other counters are unchanged. Thus the invariant is preserved for every event. QED.

## Theorem 2 — resolution of one detected finite cycle under model assumptions
Suppose (i) the detector returns a nonempty set of processes participating in a currently detected cycle; (ii) a selected victim is terminated on its C-th victimization and all its locks/resources are released atomically; (iii) the detector is invoked again after each victim event; and (iv) no new arrivals or lock acquisitions introduce edges into the particular cycle being considered. Then the particular cycle cannot persist through infinitely many victim events: each event permanently removes at least one process from its current candidate cycle or reduces its retained work by rollback, and no process can be victimized more than C times. In the finite initial cycle participant set, there are at most C times the number of participants victim events before all participants are either removed or no longer part of that cycle.

**Important qualification:** the simulator's detector and scheduler do not establish all assumptions for a real database. This is a conditional model-level argument, not a general starvation-freedom theorem. New arrivals, changing wait-for graphs, non-atomic integration, detector false negatives, or external lock managers can invalidate the argument. Termination is a severe cost and must be measured and reported.

## What is and is not proven
- Proven by the selector invariant: lifetime victimizations per process are at most C in `path-a-bounded`.
- Conditional: a fixed finite detected cycle is dismantled under the explicit assumptions above.
- Not proven: starvation freedom for nonterminated processes, bounded completion time, throughput improvement, or correctness/performance in PostgreSQL/InnoDB.
- The older `path-a` emergency-enabled mode is not covered by this theorem. `path-a-strict` has a counter cap but can leave a cycle unresolved when all candidates are capped.

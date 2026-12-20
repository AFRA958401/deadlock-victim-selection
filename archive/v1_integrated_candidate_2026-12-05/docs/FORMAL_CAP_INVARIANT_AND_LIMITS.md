# Formal invariant for Path A strict bounded victim selection

## Definitions
For each process `p`, let `v_p` be its regular victim-selection counter. Let the configured cap be integer `C >= 1`. Rollover and emergency override are disabled in strict mode.

## Claim (regular victim cap)
Under the selector's state-update rule, every process is selected as a regular victim at most `C` times over the selector lifetime.

## Proof by induction
**Base case:** at initialization, `v_p = 0`, so `0 <= v_p <= C`.
**Inductive step:** assume the invariant holds before a selection. A process is eligible only if `v_p < C`. A regular victim selection increments its counter by exactly one, therefore the selected process has `v'_p = v_p + 1 <= C`; every other counter remains unchanged. Thus all counters remain in `[0,C]`.
**Termination of regular eligibility:** once `v_p = C`, the eligibility predicate excludes `p`, so no later regular selection can choose it.

## Explicit limits
This is a proof of a counter bound, **not** a deadlock-resolution, starvation-freedom, bounded waiting, or system-progress theorem. If all cycle participants reach the cap, strict mode returns no victim; the deadlock may remain unresolved. Emergency override and epoch rollover invalidate the lifetime-bound claim and are not included in the strict-mode proof.

## Assumptions to validate in an implementation
1. Counter updates are atomic with victim decision.
2. Counters are not reset or corrupted during the policy lifetime.
3. Strict mode uses neither rollover nor emergency override.
4. Only selections through the regular eligibility path increment the regular counter.
5. The policy's actual implementation uses the same eligibility and update rules.

The current simulator/unit tests verify the model behavior only. They do not establish these assumptions for PostgreSQL or another database engine.


## Stronger bounded-termination alternative
A separate `path-a-bounded` variant has been added. It uses a lifetime counter (not an epoch counter), excludes processes at C victimizations, and terminates/releases a process exactly when its C-th victimization occurs. Its per-process bound follows by induction. A conditional finite-cycle resolution argument and assumptions are documented in `FORMAL_PATH_A_BOUNDED_TERMINATION.md`. This is not starvation freedom for surviving processes and is not evidence from a database engine.

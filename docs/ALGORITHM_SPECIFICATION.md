# Precise specification of the victim-selection policies

This document specifies every factor, weight, normalisation rule and edge case of the policies in
`src/simulation.py` (legacy, frozen) and `src/sim_general.py` (v2, identical at default settings).
Line-level behaviour is verified by `tests/test_legacy_simulator.py`.

## 1. When a victim is chosen

* Legacy trigger (`detection="stall"`): only when no process is running and at least one is blocked.
* Deadlocked set: the multi-instance finish/work reduction over the blocked processes, with
  Work initialised to the free units (plus, for the v2 periodic/immediate triggers, the units held by
  running processes, which are treated as able to finish). A process holding nothing is finishable.
* Candidate set D: deadlocked processes that lie on a directed cycle of the wait-for graph over the
  deadlocked set, where i -> j if j holds at least one unit of the type i requests.
* After a victim is removed the system re-settles (grants, then detection again) in the same tick, so
  several victims can be chosen in one tick if several cycles exist.

**Lemma 1 (non-empty, well-defined candidate set).** In this model a blocked process never requests
a type it already holds (the second request is for a different type; a restarted process holds
nothing). Every unit is either free, held by a finishable process (and therefore added to Work), or
held by a deadlocked process. A deadlocked process i requests more units than Work contains, so a
deadlocked process holds units of i's type; hence every deadlocked process has an outgoing edge to
another deadlocked process, the finite graph contains a cycle, and D is non-empty whenever a deadlock
exists. Every member of D holds at least one unit and has completed its first phase, so its
current-attempt work is at least 2 ticks. (Checked on 4,000 random states in `tests/test_oracle.py`.)

## 2. Factors (all computed over D only)

For candidate i with current-attempt work w_i, victim count v_i, priority q_i in {1..5} (5 = most
important), held units H_i and outstanding request size Q_i, with cap M (default 5):

| Factor | Definition | Range | Direction |
|---|---|---|---|
| expected cost | e_i = w_i + (T if v_i + 1 >= M else P), P = 2, T = 5 | e_i >= 2 | |
| cost c_i | e_i / max_{j in D} e_j | (0, 1] | cheaper -> more likely victim |
| history h_i | min(v_i / M, 1) | [0, 1] | more history -> protected |
| priority p_i | (q_i - 1) / 4 | [0, 1] | more important -> protected |
| resource r_i | ((1 - H_i / max_j H_j) + Q_i / max_j Q_j) / 2 | (0, 1) | holds more, needs less -> more likely victim |

Normalisers are never zero: max e >= 2 (Lemma 1), max H >= 1, max Q >= 1. The score is
S_i = l_c c_i + l_h h_i + l_p p_i + l_r r_i with non-negative weights summing to 1, so S_i is in
[0, 1]. The victim is argmin S_i; ties (within 1e-12) go to the lowest process id.

## 3. Weights

* Fixed Weight: (l_c, l_h, l_p, l_r) = (0.40, 0.30, 0.15, 0.15).
* Adaptive: rho = mean_{i in D} h_i; l_h = clip(l0 + a C + b rho, 0.20, 0.60) with
  (l0, a, b) = (0.20, 0.20, 0.20); the rest is split 0.40 : 0.15 : 0.15, i.e.
  l_c = (1 - l_h) * 4/7, l_p = l_r = (1 - l_h) * 1.5/7.

**Observation 1 (the clip never binds for the default coefficients).** For C, rho in [0, 1],
0.20 + 0.20 C + 0.20 rho lies in [0.20, 0.60], so the clip is inactive. It binds only for the
coefficient variants: high (0.30, 0.30, 0.30) reaches the 0.60 ceiling when C + rho >= 1, and low
(0.10, 0.10, 0.10) is held at the 0.20 floor when C + rho <= 1.

**Observation 2 (Adaptive coincides with Fixed Weight on a line).** The Fixed Weight vector is the
Adaptive vector with l_h = 0.30, so the two policies are identical whenever C + rho = 0.5. In the
legacy design, at C = 0.5 they are identical whenever no candidate has been victimised before
(rho = 0). Elsewhere the history weight differs from 0.30 by 0.20 |C + rho - 0.5|, i.e. by at most
0.06 at C = 0.2 or 0.8 when rho = 0. The measured decision agreement is reported in
`results/tables/v2_decision_agreement.csv`.

* Ablations set one weight of the Adaptive vector to 0 and renormalise the other three.
* `W[a,b,c,d]` (v2): fixed weights in the order cost, history, priority, resource, normalised to sum 1.
  `Tuned Weight` is the vector selected on training seeds by experiment E5.

## 4. Single-factor and comparison rules

| Policy | Victim |
|---|---|
| Minimum Cost | argmin (e_i, pid) |
| Lowest Priority | argmin (q_i, pid) |
| Minimum History | argmin (v_i, pid) |
| Youngest First | argmax (arrival_i, -pid) (latest arrival; fixed population, not wound-wait) |
| Random (v2) | uniform over D sorted by pid, from a per-run stream independent of the workload |
| Wait-Die (v2) | prevention, see `src/sim_general.py` docstring; no detection or victim choice needed |
| Wound-Wait (v2) | prevention, see `src/sim_general.py` docstring |

## 5. Recovery and restart

The victim loses its current-attempt work, releases all units and either (a) is terminated, if this
is its M-th victimisation, or (b) restarts its first request. Legacy restart (`restart_queue="legacy"`):
the victim re-enters the queue with wait_since = current tick; the grant order is (wait_since, pid), so
a victim with a lower pid can be served before a process that started waiting in the same tick, and may
re-acquire the unit it just released while a cycle partner still waits for it. v2 option
`restart_queue="back"` places the victim strictly behind every process already waiting. Experiment E2
measures how often the legacy rule matters and whether conclusions change.

## 6. Bounded victimisation and what is not guaranteed

**Proposition 1 (per-process bound).** Under every detection-and-recovery policy in this model, each
process is selected as a victim at most M times, and a run has at most M * n victim events.
*Proof.* A process's victim count increases by one per selection; at the M-th selection it is
terminated, and terminated processes never re-enter the blocked set, so they are never candidates.

This bound is enforced by the termination rule, not by the scoring function: any candidate can be
chosen whenever its score is lowest, and the history factor only makes repeated selection less likely.

**Not guaranteed (and not claimed):**
1. Completion: a process may be terminated (a failure outcome) or still be unfinished at the horizon.
2. Freedom from starvation at allocation: grants scan the queue in order and give units to any request
   that fits, so a request for two units can be overtaken repeatedly by one-unit requests without ever
   being victimised. E6 counts processes still waiting at the horizon after at least 100 ticks without
   having been a victim.
3. Freedom from starvation under Wait-Die/Wound-Wait holds in the classic transaction model because
   timestamps are retained; in this finite-horizon model it is not proved, only the absence of deadlock
   is tested.

## 7. What is and is not new

Weighted, cost-, priority- and history-based victim selection all appear in prior work (paper refs
[3], [5], [15], [24], [34]). The specific element evaluated here is the rule that moves the history
weight with the configured contention C and the candidates' mean history rho. Observation 2 shows that,
for the default coefficients, this rule is a small perturbation of the fixed weighting, which explains
the near-identical results of Adaptive and Fixed Weight. The paper's contribution is therefore an
empirical, reproducible evaluation (with a validated simulator, faithful timestamp baselines and a
frozen analysis plan), not a new algorithm with a new guarantee.

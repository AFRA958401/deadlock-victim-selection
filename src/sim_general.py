"""
sim_general.py - generalised deadlock victim-selection simulator (v2.0.0).

A superset of simulation.py (the frozen legacy simulator). With the default Model() it executes
exactly the same operations, in the same order, with the same random-number stream, and returns
the same keys as simulation.run(); tests/test_equivalence.py and tools/check_legacy_regeneration.py
verify this on the full legacy design (byte-identical CSV files).

Generalisations (all off by default):
  instances        identical units per resource type (legacy 2); request sizes are capped at it
  arrival          'window' (legacy: uniform over the first 80 ticks), 'poisson' (exponential
                   inter-arrival times over the first 250 ticks) or 'bursty' (four bursts)
  skew             0 = uniform resource-type choice (legacy); s > 0 = Zipf(s) hotspot popularity
  detection        'stall' (legacy: detect only when every active process is blocked),
                   'periodic' (every `period` ticks, also while other processes run) or
                   'immediate' (every tick); running processes are treated as able to finish
  restart_queue    'legacy' (restarted victim gets wait_since = now; ties broken by pid, so a
                   victim can be re-granted the unit it just released ahead of a process that
                   blocked in the same tick) or 'back' (strictly behind every waiting process)
  penalties / cap  restart_penalty, termination_penalty, max_victims
  extended_metrics adds measured contention, fairness and waiting metrics

Additional comparison policies: 'Random', 'Wait-Die', 'Wound-Wait', and fixed-weight scores
written as 'W[cost,history,priority,resource]'.

Wait-Die / Wound-Wait (timestamp deadlock prevention, adapted to multi-unit resources):
  * timestamp = (original arrival time, pid), kept across restarts (the property that gives these
    schemes their freedom from starvation);
  * the rule is applied whenever a process that already holds resources has a request that cannot
    be granted (a process holding nothing cannot be part of a wait-for cycle and simply waits);
  * Wait-Die: if any current holder of the requested type is older, the requester is aborted
    ("dies"); otherwise it waits (waits only point from older to younger processes);
  * Wound-Wait: the requester aborts ("wounds") younger holders of the requested type, youngest
    first, until enough units are free; if older holders remain it waits (waits only point from
    younger to older processes);
  * the rule is re-evaluated every tick, an aborted process restarts at the back of the queue and
    retries from the next tick, and aborted processes are never terminated by the victim cap;
  * aborts are counted as restarts/victimisations so cost metrics are comparable; a deadlock
    should never be detected under these policies (checked by the test suite).
"""
import math
import random
from dataclasses import dataclass, replace
import numpy as np

HORIZON = 500
ARRIVAL_WINDOW = 80
MAX_VICTIMS = 5
RESTART_PENALTY = 2
TERMINATION_PENALTY = 5

POLICIES = ["Adaptive", "Fixed Weight", "Lowest Priority", "Minimum Cost", "Minimum History"]
SUPPLEMENTARY = ["Adaptive", "Ablation - cost", "Ablation - history", "Ablation - priority",
                 "Ablation - resource", "AdaptiveHighWeights", "AdaptiveLowWeights"]
EXTRA_BASELINES = ["Youngest First", "Random", "Wait-Die", "Wound-Wait"]
PREVENTION = ("Wait-Die", "Wound-Wait")


@dataclass(frozen=True)
class Model:
    horizon: int = HORIZON
    arrival_window: int = ARRIVAL_WINDOW
    max_victims: int = MAX_VICTIMS
    restart_penalty: int = RESTART_PENALTY
    termination_penalty: int = TERMINATION_PENALTY
    instances: int = 2
    arrival: str = "window"
    arrival_span: int = 250
    skew: float = 0.0
    detection: str = "stall"
    period: int = 10
    restart_queue: str = "legacy"
    extended_metrics: bool = False

    def is_legacy_workload(self):
        return self.instances == 2 and self.arrival == "window" and self.skew == 0.0 \
            and self.arrival_window == ARRIVAL_WINDOW


LEGACY = Model()


class Proc:
    def __init__(self, pid, arrival, priority, r1, u1, r2, u2, d1, d2):
        self.pid, self.arrival, self.priority = pid, arrival, priority
        self.r1, self.u1, self.r2, self.u2, self.d1, self.d2 = r1, u1, r2, u2, d1, d2
        self.planned = d1 + (d2 if r2 is not None else 0)
        self.victims = 0
        self.ts = (arrival, pid)          # timestamp for Wait-Die / Wound-Wait (never reset)
        self.wait_tie = 0                 # 1 = placed behind processes that blocked this tick
        self.retry_after = -1             # prevention schemes: aborted process retries next tick
        self.max_wait = 0
        self.reset()
        self.finish_time = None

    def reset(self):
        self.state = "future"
        self.work_done = 0
        self.left = 0
        self.wait_since = 0
        self.alloc = {}

    def request(self):
        return (self.r1, self.u1) if self.state == "wait1" else (self.r2, self.u2)

    def held_units(self):
        return sum(self.alloc.values())


# ------------------------------------------------------------------ workload
def _zipf_choice(rng, R, s, exclude=None):
    types = [r for r in range(R) if r != exclude]
    w = [1.0 / (r + 1) ** s for r in types]
    return rng.choices(types, weights=w, k=1)[0]


def make_workload(n, R, C, seed, model=LEGACY):
    """Same (n, R, C, seed, model) always gives the same workload, for every policy.
    The legacy random stream is consumed identically in every model, so resource demands,
    priorities and durations stay paired across workload variants; variants that change
    arrivals or resource popularity draw from separate, named streams."""
    rng = random.Random(f"{n}-{R}-{C}-{seed}")
    procs = []
    for pid in range(n):
        r1 = rng.randrange(R)
        r2, u2, d2 = None, 0, 0
        if rng.random() < C:
            r2 = rng.choice([r for r in range(R) if r != r1])
            u2, d2 = rng.randint(1, 2), rng.randint(5, 15)
        procs.append(Proc(pid, rng.randint(0, ARRIVAL_WINDOW - 1), rng.randint(1, 5),
                          r1, rng.randint(1, 2), r2, u2, rng.randint(2, 5), d2))
    if model.is_legacy_workload():
        return procs
    if model.skew > 0:
        srng = random.Random(f"skew-{model.skew}-{n}-{R}-{C}-{seed}")
        for p in procs:
            p.r1 = _zipf_choice(srng, R, model.skew)
            if p.r2 is not None:
                p.r2 = _zipf_choice(srng, R, model.skew, exclude=p.r1)
    if model.arrival != "window" or model.arrival_window != ARRIVAL_WINDOW:
        arng = random.Random(f"arrival-{model.arrival}-{n}-{R}-{C}-{seed}")
        if model.arrival == "window":
            times = [arng.randint(0, model.arrival_window - 1) for _ in procs]
        elif model.arrival == "poisson":
            t, times = 0.0, []
            for _ in procs:
                t += arng.expovariate(n / model.arrival_span)
                times.append(min(int(t), model.horizon - 1))
        elif model.arrival == "bursty":
            centres = [int(k * model.arrival_span / 4) for k in range(4)]
            times = [arng.choice(centres) + arng.randint(0, 4) for _ in procs]
        else:
            raise ValueError(model.arrival)
        order = list(range(n))
        arng.shuffle(order)                      # which process arrives in which slot
        for p, t in zip((procs[i] for i in order), sorted(times)):
            p.arrival = t
            p.ts = (t, p.pid)
    for p in procs:
        p.u1 = min(p.u1, model.instances)
        if p.r2 is not None:
            p.u2 = min(p.u2, model.instances)
    return procs


# ------------------------------------------------------------------ detection
def detect_deadlock(blocked, avail):
    """Multi-instance finish/work procedure. Returns (deadlocked processes, final Work)."""
    work = list(avail)
    finish = {p.pid: p.held_units() == 0 for p in blocked}
    changed = True
    while changed:
        changed = False
        for p in blocked:
            rtype, units = p.request()
            if not finish[p.pid] and units <= work[rtype]:
                for t, u in p.alloc.items():
                    work[t] += u
                finish[p.pid] = True
                changed = True
    return [p for p in blocked if not finish[p.pid]], work


def cycle_members(dead, work):
    """Keep only the deadlocked processes that lie on a cycle of the wait-for graph."""
    waits_for = {}
    for p in dead:
        rtype, units = p.request()
        waits_for[p.pid] = [q.pid for q in dead
                            if q.pid != p.pid and units > work[rtype] and q.alloc.get(rtype, 0) > 0]
    members = []
    for p in dead:
        seen, stack = set(), list(waits_for[p.pid])
        while stack:
            x = stack.pop()
            if x == p.pid:
                members.append(p)
                break
            if x not in seen:
                seen.add(x)
                stack.extend(waits_for[x])
    return members


# ------------------------------------------------------------- victim policies
def expected_cost(p, model=LEGACY):
    penalty = model.termination_penalty if p.victims + 1 >= model.max_victims else model.restart_penalty
    return p.work_done + penalty


def score_choice(cands, weights_fn, C, model=LEGACY):
    """Four-factor score S = lc*c + lh*h + lp*p + lr*r ; smallest score is the victim."""
    max_cost = max(expected_cost(p, model) for p in cands)
    max_held = max(p.held_units() for p in cands)
    max_req = max(p.request()[1] for p in cands)
    h = {p.pid: min(p.victims / model.max_victims, 1) for p in cands}
    rho = sum(h.values()) / len(cands)
    lc, lh, lp, lr = weights_fn(C, rho)
    best = None
    for p in sorted(cands, key=lambda q: q.pid):
        c = expected_cost(p, model) / max_cost
        pr = (p.priority - 1) / 4
        r = ((1 - p.held_units() / max_held) + p.request()[1] / max_req) / 2
        s = lc * c + lh * h[p.pid] + lp * pr + lr * r
        if best is None or s < best[0] - 1e-12:
            best = (s, p)
    return best[1]


def adaptive_weights(lam0=0.20, alpha=0.20, beta=0.20, omit=None):
    def f(C, rho):
        lh = min(max(lam0 + alpha * C + beta * rho, 0.20), 0.60)
        rest = (1 - lh) / 0.70
        w = [0.40 * rest, lh, 0.15 * rest, 0.15 * rest]
        if omit is not None:
            w[omit] = 0.0
            total = sum(w)
            w = [x / total for x in w]
        return w
    return f


def parse_weights(policy):
    vals = [float(x) for x in policy[2:-1].split(",")]
    if len(vals) != 4 or any(v < 0 for v in vals) or sum(vals) <= 0:
        raise ValueError(policy)
    s = sum(vals)
    return [v / s for v in vals]


def choose_victim(policy, cands, C, model=LEGACY, rng=None):
    if policy == "Minimum Cost":
        return min(cands, key=lambda p: (expected_cost(p, model), p.pid))
    if policy == "Lowest Priority":
        return min(cands, key=lambda p: (p.priority, p.pid))
    if policy == "Minimum History":
        return min(cands, key=lambda p: (p.victims, p.pid))
    if policy == "Youngest First":
        return max(cands, key=lambda p: (p.arrival, -p.pid))
    if policy == "Random":
        return sorted(cands, key=lambda p: p.pid)[rng.randrange(len(cands))]
    if policy == "Fixed Weight":
        return score_choice(cands, lambda C, rho: [0.40, 0.30, 0.15, 0.15], C, model)
    if policy == "Adaptive":
        return score_choice(cands, adaptive_weights(), C, model)
    if policy.startswith("Ablation - "):
        omit = ["cost", "history", "priority", "resource"].index(policy.split(" - ")[1])
        return score_choice(cands, adaptive_weights(omit=omit), C, model)
    if policy == "AdaptiveHighWeights":
        return score_choice(cands, adaptive_weights(0.30, 0.30, 0.30), C, model)
    if policy == "AdaptiveLowWeights":
        return score_choice(cands, adaptive_weights(0.10, 0.10, 0.10), C, model)
    if policy.startswith("W[") and policy.endswith("]"):
        w = parse_weights(policy)
        return score_choice(cands, lambda C, rho: w, C, model)
    if policy in PREVENTION:      # safety net only: these policies should never deadlock
        return min(cands, key=lambda p: (p.victims, p.pid))
    raise ValueError(policy)


# ------------------------------------------------------------------ one run
def run(policy, n, R, C, seed, model=LEGACY, observer=None):
    """observer(now, procs, avail, model) is called after resource settlement in every tick;
    it must not modify state (used by the validation tests)."""
    procs = make_workload(n, R, C, seed, model)
    avail = [model.instances] * R
    stats = dict(work_lost=0, restarts=0, terminated=0, events=0, unresolved_deadlocks=0,
                 regrants=0, aborts=0, deadlocks_detected=0)
    ext = model.extended_metrics
    prevention = policy in PREVENTION
    vrng = random.Random(f"victim-{policy}-{n}-{R}-{C}-{seed}") if policy == "Random" else None
    blocked_frac, dead_ticks = [], 0

    def release(p):
        for t, u in p.alloc.items():
            avail[t] += u
        p.alloc = {}

    def enter_wait(p, state, now, behind=False):
        p.state, p.wait_since = state, now
        p.wait_tie = 1 if behind else 0

    def grant_waiting(now):
        waiting = sorted((p for p in procs if p.state in ("wait1", "wait2") and p.retry_after <= now),
                         key=lambda p: (p.wait_since, p.wait_tie, p.pid))
        for p in waiting:
            rtype, units = p.request()
            if avail[rtype] >= units:
                avail[rtype] -= units
                p.alloc[rtype] = units
                if ext:
                    p.max_wait = max(p.max_wait, now - p.wait_since)
                p.state = "run1" if p.state == "wait1" else "run2"
                p.left = p.d1 if p.state == "run1" else p.d2

    def victimise(v, now, abort=False):
        stats["work_lost"] += v.work_done
        v.victims += 1
        release(v)
        if not abort and v.victims >= model.max_victims:
            v.state = "dead"
            stats["terminated"] += 1
        else:
            stats["restarts"] += 1
            v.reset()
            enter_wait(v, "wait1", now, behind=(model.restart_queue == "back" or abort))
            if abort:
                v.retry_after = now + 1

    def prevention_step(now):
        """Apply Wait-Die / Wound-Wait to hold-and-wait requesters. Returns True if anyone aborted."""
        acted = False
        waiting = sorted((p for p in procs if p.state == "wait2" and p.held_units() > 0),
                         key=lambda p: (p.wait_since, p.wait_tie, p.pid))
        for p in waiting:
            if p.state != "wait2":
                continue
            rtype, units = p.request()
            if avail[rtype] >= units:
                continue
            holders = [q for q in procs if q is not p and q.alloc.get(rtype, 0) > 0]
            if policy == "Wait-Die":
                if any(q.ts < p.ts for q in holders):
                    victimise(p, now, abort=True); stats["aborts"] += 1; acted = True
            else:
                younger = sorted((q for q in holders if q.ts > p.ts), key=lambda q: q.ts, reverse=True)
                for q in younger:
                    if avail[rtype] >= units:
                        break
                    victimise(q, now, abort=True); stats["aborts"] += 1; acted = True
        return acted

    def detection_due(now):
        if model.detection == "immediate":
            return True
        if model.detection == "periodic":
            return now % model.period == 0
        return False

    def find_deadlock(include_running):
        blocked = [p for p in procs if p.state in ("wait1", "wait2")]
        if not blocked:
            return blocked, [], None
        base = list(avail)
        if include_running:
            for p in procs:
                if p.state in ("run1", "run2"):
                    for t, u in p.alloc.items():
                        base[t] += u
        dead, work = detect_deadlock(blocked, base)
        return blocked, dead, work

    def settle(now):
        watch = None          # (victim, cycle partners waiting for the type the victim will request)
        while True:
            grant_waiting(now)
            if watch is not None:
                v, partners = watch
                if v.state == "run1" and any(q.state in ("wait1", "wait2") for q in partners):
                    stats["regrants"] += 1   # victim re-acquired the type a cycle partner waits for
                watch = None
            if prevention and prevention_step(now):
                continue
            running = any(p.state in ("run1", "run2") for p in procs)
            if model.detection == "stall":
                if running:
                    return
            elif not detection_due(now):
                return
            blocked, dead, work = find_deadlock(include_running=running)
            if not blocked:
                return
            cands = cycle_members(dead, work) if dead else []
            if not cands:
                return
            stats["deadlocks_detected"] += 1
            v = choose_victim(policy, cands, C, model, vrng)
            if v is None:
                stats["unresolved_deadlocks"] += 1
                return
            stats["events"] += 1
            victimise(v, now)
            if ext and v.state == "wait1":
                rt = v.request()[0]
                watch = (v, [q for q in cands if q is not v and q.state in ("wait1", "wait2")
                             and q.request()[0] == rt])

    for now in range(model.horizon):
        for p in procs:
            if p.state == "future" and p.arrival <= now:
                enter_wait(p, "wait1", now)
        settle(now)
        if observer is not None:
            observer(now, procs, avail, model)
        if ext:
            active = [p for p in procs if p.state not in ("future", "done", "dead")]
            if active:
                blocked_frac.append(sum(p.state in ("wait1", "wait2") for p in active) / len(active))
            _, dead_now, _ = find_deadlock(include_running=True)
            dead_ticks += len(dead_now)
        for p in procs:
            if p.state in ("run1", "run2"):
                p.left -= 1
                p.work_done += 1
                if p.left == 0:
                    if p.state == "run1" and p.r2 is not None:
                        enter_wait(p, "wait2", now + 1)
                    else:
                        release(p)
                        p.state, p.finish_time = "done", now + 1

    n_ = n
    done = [p for p in procs if p.state == "done"]
    unfinished = [p for p in procs if p.state not in ("done", "dead")]
    progress = [1.0 if p.state == "done" else 0.0 if p.state == "dead"
                else p.work_done / p.planned for p in procs]
    jain = sum(progress) ** 2 / (n_ * sum(x * x for x in progress)) if any(progress) else 1.0
    turn = [p.finish_time - p.arrival for p in done]
    pct = (lambda q: float(np.percentile(turn, q))) if turn else (lambda q: float("nan"))
    out = dict(
        policy=policy, n_processes=n, n_resources=R, contention=C, seed=seed,
        completed=len(done), terminated=stats["terminated"], unfinished=len(unfinished),
        throughput=len(done) / model.horizon,
        recovery_cost=stats["work_lost"] + model.restart_penalty * stats["restarts"]
                      + model.termination_penalty * stats["terminated"],
        work_lost=stats["work_lost"], restarts=stats["restarts"],
        recovery_time=stats["events"] * 1 + stats["aborts"],
        repeat_proxy=sum(1 for p in unfinished if p.victims >= 3),
        unresolved_deadlocks=stats["unresolved_deadlocks"],
        max_victimisations=max(p.victims for p in procs), jain=jain,
        mean_turnaround=float(np.mean(turn)) if turn else float("nan"),
        p95_turnaround=pct(95), p99_turnaround=pct(99))
    if ext:
        vc = np.array(sorted(p.victims for p in procs), dtype=float)
        gini = float((2 * np.arange(1, n_ + 1) - n_ - 1).dot(vc) / (n_ * vc.sum())) if vc.sum() else 0.0
        for p in unfinished:
            if p.state in ("wait1", "wait2"):
                p.max_wait = max(p.max_wait, model.horizon - p.wait_since)
        out.update(
            deadlocks_detected=stats["deadlocks_detected"], aborts=stats["aborts"],
            immediate_regrants=stats["regrants"],
            measured_blocked_fraction=float(np.mean(blocked_frac)) if blocked_frac else 0.0,
            deadlocked_process_ticks=dead_ticks,
            procs_victimised_2plus=int((vc >= 2).sum()), procs_victimised_3plus=int((vc >= 3).sum()),
            victim_gini=gini, max_wait=max(p.max_wait for p in procs),
            long_wait_unfinished=sum(1 for p in unfinished if p.state in ("wait1", "wait2")
                                     and model.horizon - p.wait_since >= 100 and p.victims == 0),
            high_priority_completed=sum(1 for p in done if p.priority >= 4),
            high_priority_terminated=sum(1 for p in procs if p.state == "dead" and p.priority >= 4))
    return out


def with_model(**kw):
    return replace(LEGACY, **kw)

"""Path A bounded-victimisation selector and runtime contention estimation.

Research prototype. Regular selections are capped. An optional emergency override
selects a capped candidate and marks it separately; emergency selections are outside
the regular cap. Neither mode proves starvation freedom or eventual completion.
"""
from dataclasses import dataclass
from itertools import product
from statistics import mean

@dataclass
class RuntimeContentionEstimator:
    alpha: float = 0.25
    estimate: float = 0.0
    initialized: bool = False
    def update(self, blocked_fraction: float, request_pressure: float) -> float:
        x = min(1.0, max(0.0, 0.5*blocked_fraction + 0.5*request_pressure))
        self.estimate = x if not self.initialized else self.alpha*x+(1-self.alpha)*self.estimate
        self.initialized = True
        return self.estimate

@dataclass(frozen=True)
class PathAConfig:
    victim_cap: int = 3
    emergency_epoch_rollover: bool = False
    emergency_override: bool = False
    weights: tuple = (0.40, 0.30, 0.15, 0.15) # recovery cost, history, priority, resources

@dataclass
class Candidate:
    pid: int
    victim_count: int
    cost_norm: float
    priority_norm: float
    resource_norm: float
    eligible: bool = True
    emergency_victim_count: int = 0
    emergency_pending: bool = False


def normalized_weights(weights):
    if len(weights)!=4 or any(w<0 for w in weights) or sum(weights)<=0:
        raise ValueError("four non-negative weights with positive sum required")
    total=sum(weights)
    return tuple(w/total for w in weights)


def bounded_history(victim_count, cap):
    if cap < 1: raise ValueError("cap must be >= 1")
    return min(max(victim_count,0)/cap,1.0)


def path_a_score(c, cap, weights):
    w=normalized_weights(weights)
    h=bounded_history(c.victim_count,cap)
    return w[0]*c.cost_norm+w[1]*h+w[2]*c.priority_norm+w[3]*c.resource_norm


def select_path_a(candidates, config=PathAConfig()):
    eligible=[c for c in candidates if c.eligible and c.victim_count < config.victim_cap]
    emergency=False
    if not eligible:
        if config.emergency_epoch_rollover:
            # Legacy rollover weakens the count bound to a per-epoch bound.
            for c in candidates: c.victim_count = 0
            eligible=[c for c in candidates if c.eligible]
        elif config.emergency_override:
            # Emergency selection is outside the regular cap and marked separately.
            eligible=[c for c in candidates if c.eligible]; emergency=True
        else:
            return None
    if not eligible: return None
    chosen=min(eligible,key=lambda c:(path_a_score(c,config.victim_cap,config.weights),c.pid))
    chosen.emergency_pending=emergency
    return chosen


def lifetime_cap_invariant(candidates, cap):
    """Return whether every regular victim counter is within the lifetime cap.

    This checks the selector's invariant only; emergency selections are tracked
    separately and do not increment the regular counter in this prototype.
    """
    if cap < 1:
        raise ValueError("cap must be >= 1")
    return all(0 <= c.victim_count <= cap for c in candidates)


def eligible_regular_victims(candidates, cap):
    """Expose the regular-mode eligible set for assertions/diagnostics."""
    if cap < 1:
        raise ValueError("cap must be >= 1")
    return [c.pid for c in candidates if c.eligible and 0 <= c.victim_count < cap]

def cap_invariant_proof(cap):
    if cap < 1: raise ValueError("cap must be >= 1")
    return (f"Lifetime-cap invariant (rollover disabled): each process has victim_count in [0,{cap}]. "
            "Initially count=0. A selection is permitted only when count < cap; selection increments by one, "
            "so the resulting count is at most cap. A process at cap is thereafter ineligible. "
            "By induction, no process can be selected more than cap times. This does not prove starvation freedom, "
            "completion, or deadlock resolution; with emergency override disabled, if every cycle member is capped, recovery returns no victim. Emergency override is outside this invariant.")


def grid_tune_weights(train_rows, candidate_weight_grid=None, objective="wasted_work"):
    """Tune only on training rows. Rows map each weight tuple to its objective score."""
    if not train_rows: raise ValueError("training rows required")
    if candidate_weight_grid is None:
        vals=(0.0,0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0)
        candidate_weight_grid=[t for t in product(vals,repeat=4) if abs(sum(t)-1)<1e-9]
    scores=[]
    for weights in candidate_weight_grid:
        collected=[r[objective][weights] for r in train_rows if objective in r and weights in r[objective]]
        if collected: scores.append((mean(collected),weights))
    if not scores: raise ValueError("No objective scores found for candidate weight grid")
    return min(scores)[1]


def sensitivity_plan():
    return {"victim_cap":[1,2,3,4,5],"restart_penalty":[0,1,2,5,10],
            "termination_penalty":[0,2,5,10,20],"weights":"simplex grid; train-only tuning",
            "runtime_estimator_alpha":[0.1,0.25,0.5,0.75],
            "detection_timing":["immediate","periodic","timeout"],
            "load_levels":["light","medium","heavy","saturated"],
            "resource_instances":[1,2,4,8],"cycle_lengths":[2,3,4,6,8],
            "arrivals":"Poisson/continuous; train-validation-test by workload and seed"}

if __name__ == '__main__':
    print(cap_invariant_proof(PathAConfig().victim_cap))

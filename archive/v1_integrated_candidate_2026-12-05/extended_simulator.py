"""Expanded experimental simulator for supervisor-requested robustness tests.

This is an independent experimental track; it does not overwrite legacy results.
Synthetic workload model only. Database-engine/TPC-C validation is not implemented here.
"""
from __future__ import annotations
import math, random
from dataclasses import dataclass, field
from collections import defaultdict
from itertools import combinations

@dataclass
class Job:
    jid: int
    arrival: float
    priority: int
    requests: list[tuple[int,int,float]]  # resource, units, service duration
    idx: int = 0
    state: str = 'future'
    alloc: dict[int,int] = field(default_factory=dict)
    work: float = 0.0
    lost: float = 0.0
    victims: int = 0
    wait_started: float|None = None
    total_wait: float = 0.0
    finish: float|None = None
    termination_time: float|None = None
    restart_count: int = 0
    victim_epoch_count: int = 0
    emergency_victims: int = 0
    regular_victims_total: int = 0
    emergency_pending: bool = False

    def current(self): return self.requests[self.idx] if self.idx < len(self.requests) else None
    def planned_work(self): return sum(x[2] for x in self.requests)

@dataclass
class Config:
    n_jobs: int=50
    n_resources: int=5
    instances: int=2
    load: float=0.65 # arrival intensity relative to capacity (approx)
    horizon: int=500
    cycle_length: int=2
    detection: str='immediate' # immediate, periodic, timeout
    detect_interval: int=5
    detect_timeout: int=10
    victim_cap: int=3
    path_a_epoch_rollover: bool=False  # deprecated; kept for compatibility, do not use in confirmatory runs
    path_a_emergency_override: bool=True
    max_victimisations: int|None=None  # None disables process termination
    restart_penalty: float=2
    termination_penalty: float=5
    seed: int=1
    arrival_mode: str='poisson'
    custom_weights: tuple[float,float,float,float]|None=None # cost, history, priority, remaining-work

POLICY_NAMES=['random','minimum-cost','lowest-priority','minimum-history','fixed-weight','adaptive-runtime','path-a','sqlserver-inspired','innodb-inspired','weight-based-proxy','small-case-oracle','wound-wait-proxy','wait-die-proxy','path-a-strict','path-a-bounded']

class RuntimeContestion:
    """EWMA of observed blocked fraction and per-resource request pressure.

    `pressure` is computed from waiting demand divided by resource-instance
    capacity, not from mean request size (which was constant in the old model).
    """
    def __init__(self, alpha=.25): self.alpha=alpha; self.value=0.; self.init=False
    def update(self, blocked, pressure):
        x=max(0,min(1,.5*blocked+.5*pressure)); self.value=x if not self.init else self.alpha*x+(1-self.alpha)*self.value; self.init=True; return self.value

def observed_resource_pressure(waiting, n_resources, instances):
    demand=[0.0]*n_resources
    for job in waiting:
        cur=job.current()
        if cur is not None:
            resource, units, _ = cur
            demand[resource] += units
    if n_resources <= 0 or instances <= 0:
        return 0.0
    # Hotspot pressure: the most demanded resource relative to its capacity.
    return min(1.0, max(demand, default=0.0) / float(instances))

def workload(cfg):
    if cfg.victim_cap < 1: raise ValueError('victim_cap must be >= 1')
    if cfg.max_victimisations is not None and cfg.max_victimisations < 1: raise ValueError('max_victimisations must be >= 1 or None')
    if cfg.cycle_length < 2 or cfg.cycle_length > cfg.n_resources:
        raise ValueError('cycle_length must be between 2 and n_resources')
    rng=random.Random(cfg.seed); jobs=[]
    base=max(.04, 1.0/max(.08,cfg.load))
    t=0.0
    for j in range(cfg.n_jobs):
        if cfg.arrival_mode=='poisson': t += rng.expovariate(1/base)
        else: t += base
        # Explicit cycle pattern: each cycle-sized batch holds a distinct resource
        # and requests the next resource in the ring. Other jobs remain single-resource.
        in_cycle=(j // cfg.cycle_length) % 2 == 0
        if in_cycle:
            pos=j % cfg.cycle_length
            first=pos
            second=(pos+1) % cfg.cycle_length
            reqs=[(first,1,rng.uniform(2,6)),(second,1,rng.uniform(4,12))]
        else:
            first=rng.randrange(cfg.n_resources)
            reqs=[(first,1,rng.uniform(2,6))]
        jobs.append(Job(j,t,rng.randint(1,5),reqs))
    return jobs

def detection_due(cfg, now, waiting):
    if cfg.detection=='immediate': return True
    if cfg.detection=='periodic': return now % max(1,cfg.detect_interval)==0
    if cfg.detection=='timeout':
        return any(j.wait_started is not None and now-j.wait_started>=cfg.detect_timeout for j in waiting)
    raise ValueError(f'unknown detection mode: {cfg.detection}')

def graph(jobs, capacity, now):
    holders=defaultdict(list)
    for j in jobs:
        for r,u in j.alloc.items():
            holders[r].append((j,u))
    edges={j.jid:set() for j in jobs if j.state=='waiting'}
    for j in jobs:
        if j.state!='waiting' or not j.current(): continue
        r,u,_=j.current(); free=capacity[r]-sum(x for _,x in holders[r])
        if free>=u: continue
        need=u-free
        for h,hu in holders[r]:
            if h.jid!=j.jid:
                edges[j.jid].add(h.jid); need-=hu
                if need<=0: break
    return edges

def cycle_nodes(edges):
    # Tarjan SCC; only cyclic SCC nodes
    idx=0; stack=[]; on=set(); ids={}; low={}; result=[]
    def visit(v):
        nonlocal idx
        ids[v]=low[v]=idx; idx+=1; stack.append(v); on.add(v)
        for w in edges.get(v,()):
            if w not in ids: visit(w); low[v]=min(low[v],low[w])
            elif w in on: low[v]=min(low[v],ids[w])
        if low[v]==ids[v]:
            comp=[]
            while True:
                w=stack.pop(); on.remove(w); comp.append(w)
                if w==v: break
            if len(comp)>1 or v in edges.get(v,set()): result.extend(comp)
    for v in edges:
        if v not in ids: visit(v)
    return sorted(set(result))

def choose_victim(policy, cand, jobs, cfg, runtime_c, rng):
    byid={j.jid:j for j in jobs}; c=[byid[x] for x in cand]
    if not c: return None
    def cost(j):
        will_terminate = (policy == 'path-a-bounded' and j.victims + 1 >= cfg.victim_cap)
        will_terminate = will_terminate or (cfg.max_victimisations is not None and j.victims + 1 >= cfg.max_victimisations)
        return j.work + cfg.restart_penalty + (cfg.termination_penalty if will_terminate else 0)
    if policy=='random': return rng.choice(c)
    if policy=='minimum-cost': return min(c,key=lambda j:(cost(j),j.jid))
    if policy=='lowest-priority': return min(c,key=lambda j:(j.priority,j.jid))
    if policy=='minimum-history': return min(c,key=lambda j:(j.victims,j.jid))
    if policy in ('sqlserver-inspired','wound-wait-proxy'): return min(c,key=lambda j:(j.priority,cost(j),j.jid))
    if policy=='innodb-inspired': return min(c,key=lambda j:(j.work,j.jid))
    if policy=='wait-die-proxy': return max(c,key=lambda j:(j.arrival,-j.jid)) # younger requester-style victim proxy
    if policy=='small-case-oracle':
        # Oracle for the *single-victim step*: enumerate each candidate and ask
        # whether removing it makes the current graph acyclic. This is exact for
        # this model when <=10 candidates; if no single candidate breaks all
        # cycles, report a cost-heuristic fallback rather than claiming optimality.
        edges=graph(jobs,[cfg.instances]*cfg.n_resources,0)
        nodes=cand[:]
        if len(nodes)>10: return min(c,key=lambda j:(cost(j),j.jid))
        breakers=[]
        for pid in nodes:
            e={v:set(w for w in edges.get(v,set()) if w!=pid) for v in edges if v!=pid}
            if not cycle_nodes(e): breakers.append(byid[pid])
        if breakers: return min(breakers,key=lambda j:(cost(j),j.jid))
        return min(c,key=lambda j:(cost(j),j.jid))
    if policy == 'path-a-bounded':
        # Hard lifetime cap: once a process has received C victimizations,
        # the simulator terminates it and releases its resources. This gives
        # a true per-process bound at the explicit cost of possible aborts.
        eligible=[j for j in c if j.victims < cfg.victim_cap]
        if not eligible: return None
        maxc=max(cost(j) for j in eligible) or 1; maxw=max(j.work for j in eligible) or 1
        h=lambda j:min(j.victims/cfg.victim_cap,1)
        rho=sum(h(j) for j in eligible)/len(eligible)
        lh=min(.6,max(.2,.2+.2*runtime_c+.2*rho)); rem=(1-lh)/.7; weights=(.4*rem,lh,.15*rem,.15*rem)
        chosen=min(eligible,key=lambda j:(weights[0]*cost(j)/maxc+weights[1]*h(j)+weights[2]*(j.priority-1)/4+weights[3]*(1-j.work/maxw),j.jid))
        chosen.emergency_pending=False
        return chosen
    if policy in ('path-a','path-a-strict'):
        eligible=[j for j in c if j.victim_epoch_count<cfg.victim_cap]
        emergency_enabled = cfg.path_a_emergency_override if policy=='path-a' else False
        # Candidate eligibility is limited by regular selections in this epoch.
        # Emergency override is explicit and tracked separately from regular cap.
        emergency=False
        if not eligible:
            if cfg.path_a_epoch_rollover:  # legacy experimental behavior; avoid in confirmatory runs
                for j in c: j.victim_epoch_count=0
                eligible=[j for j in c if j.victim_epoch_count<cfg.victim_cap]
            elif emergency_enabled:
                # Explicit progress fallback: select from capped cycle members but
                # record this separately. It does not satisfy the regular-selection cap.
                eligible=c; emergency=True
            else:
                return None
        maxc=max(cost(j) for j in eligible) or 1; maxw=max(j.work for j in eligible) or 1
        h=lambda j:min(j.victims/cfg.victim_cap,1)
        rho=sum(h(j) for j in eligible)/len(eligible)
        lh=min(.6,max(.2,.2+.2*runtime_c+.2*rho)); rem=(1-lh)/.7; weights=(.4*rem,lh,.15*rem,.15*rem)
        chosen=min(eligible,key=lambda j:(weights[0]*cost(j)/maxc+weights[1]*h(j)+weights[2]*(j.priority-1)/4+weights[3]*(1-j.work/maxw),j.jid))
        chosen.emergency_pending=emergency
        return chosen
    if policy in ('fixed-weight','adaptive-runtime','weight-based-proxy','tuned-weight'):
        if policy=='tuned-weight' and cfg.custom_weights is not None:
            w=cfg.custom_weights
            if len(w)!=4 or any(x<0 for x in w) or abs(sum(w)-1.0)>1e-8:
                raise ValueError('custom_weights must be four nonnegative values summing to 1')
        else:
            lh=.3 if policy=='fixed-weight' else min(.6,max(.2,.2+.2*runtime_c+.2*sum(j.victims for j in c)/max(1,len(c)*cfg.victim_cap)))
            rem=(1-lh)/.7; w=(.4*rem,lh,.15*rem,.15*rem)
        mc=max(cost(j) for j in c) or 1; mh=max(j.victims for j in c) or 1; mw=max(j.work for j in c) or 1
        return min(c,key=lambda j:(w[0]*cost(j)/mc+w[1]*j.victims/mh+w[2]*(j.priority-1)/4+w[3]*(1-j.work/mw),j.jid))
    return min(c,key=lambda j:(cost(j),j.jid))

def aalen_johansen_completion_quantile(observations, quantile=0.99):
    """Return the completion-time quantile from a competing-risks CIF.

    observations are (duration, cause): cause 1=successful completion,
    cause 2=termination, cause 0=administrative right-censoring. Returns None
    when the cumulative incidence of successful completion never reaches q.
    """
    if not 0 < quantile < 1:
        raise ValueError('quantile must be strictly between 0 and 1')
    obs=[(max(0.0,float(t)),int(c)) for t,c in observations]
    if not obs:
        return None
    if any(c not in (0,1,2) for _,c in obs):
        raise ValueError('cause must be 0 (censor), 1 (completion), or 2 (termination)')
    survival=1.0
    cif=0.0
    for t in sorted({t for t,_ in obs}):
        at_risk=sum(duration >= t for duration,_ in obs)
        d_complete=sum(duration == t and cause == 1 for duration,cause in obs)
        d_terminate=sum(duration == t and cause == 2 for duration,cause in obs)
        if at_risk and (d_complete or d_terminate):
            cif += survival * d_complete / at_risk
            survival *= 1.0 - (d_complete + d_terminate) / at_risk
            if cif >= quantile:
                return t
    return None


def kaplan_meier_quantile(observations, quantile=0.99):
    """KM completion-time quantile, or None if right-censoring prevents estimation."""
    if not 0 < quantile < 1:
        raise ValueError('quantile must be strictly between 0 and 1')
    obs=[(max(0.0,float(t)),bool(event)) for t,event in observations]
    if not obs:
        return None
    survival=1.0
    for t in sorted({t for t,_ in obs}):
        at_risk=sum(duration >= t for duration,_ in obs)
        events=sum(duration == t and event for duration,event in obs)
        if at_risk and events:
            survival *= (1.0-events/at_risk)
            if survival <= 1.0-quantile:
                return t
    return None

def run(policy,cfg):
    jobs=workload(cfg); cap=[cfg.instances]*cfg.n_resources; rng=random.Random(cfg.seed+991); estimator=RuntimeContestion()
    events=0; emergency_events=0; unresolved=0; wasted=0.; term=0; recover_time=0.; finished=0
    def release(j):
        for r,u in j.alloc.items(): cap[r]+=u
        j.alloc.clear()
    def attempt_grants(now):
        for j in sorted((x for x in jobs if x.state=='waiting'),key=lambda x:(x.wait_started if x.wait_started is not None else now,x.jid)):
            cur=j.current()
            if cur is None: continue
            r,u,d=cur
            if cap[r]>=u:
                cap[r]-=u; j.alloc[r]=j.alloc.get(r,0)+u; j.state='running'; j.remaining=d
                if j.wait_started is not None: j.total_wait+=now-j.wait_started; j.wait_started=None
    for now in range(cfg.horizon):
        for j in jobs:
            if j.state=='future' and j.arrival<=now: j.state='waiting'; j.wait_started=now
        attempt_grants(now)
        waiting=[j for j in jobs if j.state=='waiting']
        should_detect=detection_due(cfg,now,waiting)
        if should_detect and waiting:
            e=graph(jobs,[cfg.instances]*cfg.n_resources,now); cyc=cycle_nodes(e)
            if cyc:
                blocked_frac=len(waiting)/max(1,len([j for j in jobs if j.state not in ('future','done','terminated')]))
                press=observed_resource_pressure(waiting,cfg.n_resources,cfg.instances)
                rc=estimator.update(blocked_frac,press)
                v=choose_victim(policy,cyc,jobs,cfg,rc,rng)
                if v is None: unresolved+=1
                else:
                    events+=1; wasted+=v.work; v.lost+=v.work; v.victims+=1;
                    if v.emergency_pending: emergency_events+=1; v.emergency_victims+=1; v.emergency_pending=False
                    else: v.victim_epoch_count+=1; v.regular_victims_total+=1
                    release(v); v.work=0; recover_time+=1
                    hard_path_a_cap = (policy=='path-a-bounded' and v.victims>=cfg.victim_cap)
                    configured_termination = (cfg.max_victimisations is not None and v.victims>=cfg.max_victimisations)
                    if hard_path_a_cap or configured_termination:
                        v.state='terminated'; v.termination_time=now; term+=1
                    else:
                        v.idx=0; v.state='waiting'; v.wait_started=now; v.restart_count+=1
        for j in jobs:
            if j.state=='running':
                j.remaining-=1; j.work+=1
                if j.remaining<=0:
                    j.idx+=1
                    if j.idx>=len(j.requests): release(j); j.state='done'; j.finish=now+1; finished+=1
                    else: j.state='waiting'; j.wait_started=now+1
    done=[j for j in jobs if j.state=='done']; arrived=[j for j in jobs if j.arrival<=cfg.horizon]; future=[j for j in jobs if j.arrival>cfg.horizon]
    unfinished=[j for j in arrived if j.state!='done']
    active_unfinished=[j for j in unfinished if j.state!='terminated']
    lat=[j.finish-j.arrival for j in jobs if j.finish is not None]
    # Termination is a competing event, not ordinary right-censoring.
    # Only still-active unfinished jobs are administratively censored at horizon.
    active_censored=[cfg.horizon-j.arrival for j in active_unfinished]
    lat_all=lat+active_censored
    cif_obs=[]
    for j in arrived:
        if j.state=='done' and j.finish is not None:
            cif_obs.append((j.finish-j.arrival,1))  # successful completion
        elif j.state=='terminated' and j.termination_time is not None:
            cif_obs.append((j.termination_time-j.arrival,2))  # competing event
        else:
            cif_obs.append((cfg.horizon-j.arrival,0))  # administrative censoring
    p99_cif=aalen_johansen_completion_quantile(cif_obs,.99)
    waits=[j.total_wait+(cfg.horizon-(j.wait_started if j.wait_started is not None else cfg.horizon)) if j.state=='waiting' else j.total_wait for j in arrived]
    p99=float(__import__('numpy').percentile(lat_all,99)) if lat_all else float('nan')
    censor_frac=len(active_censored)/max(1,len(lat_all))
    high=[j for j in arrived if j.priority>=4]
    high_done=sum(j.state=='done' for j in high)
    high_term=sum(j.state=='terminated' for j in high)
    return dict(policy=policy,seed=cfg.seed,n_jobs=cfg.n_jobs,n_resources=cfg.n_resources,instances=cfg.instances,load=cfg.load,cycle_length=cfg.cycle_length,detection=cfg.detection,completed=len(done),terminated=term,unfinished=len(unfinished),active_unfinished=len(active_unfinished),not_arrived=len(future),wasted_work=wasted,throughput=finished/cfg.horizon,p99_latency_censored_proxy=p99,p99_latency_kaplan_meier=None,p99_successful_completion_cif=p99_cif,latency_censoring_fraction=censor_frac,max_wait=max(waits,default=0),high_priority_arrived=len(high),high_priority_completed=high_done,high_priority_completion_rate=high_done/max(1,len(high)),high_priority_unfinished=sum(j.state!='done' and j.state!='terminated' for j in high),high_priority_terminated=high_term,high_priority_termination_rate=high_term/max(1,len(high)),victim_events=events,emergency_victim_events=emergency_events,unresolved_deadlock_checks=unresolved,max_victimisations=max((j.victims for j in jobs),default=0),max_regular_victimisations_per_epoch=max((j.victim_epoch_count for j in jobs),default=0),max_regular_victimisations_per_process=max((j.regular_victims_total for j in jobs),default=0),max_emergency_victimisations=max((j.emergency_victims for j in jobs),default=0),path_a_emergency_override=cfg.path_a_emergency_override,path_a_epoch_rollover=cfg.path_a_epoch_rollover,max_victimisations_config=cfg.max_victimisations,path_a_hard_cap=(policy=='path-a-bounded'),termination_penalty_total=term*cfg.termination_penalty,recovery_overhead=recover_time)

if __name__=='__main__':
    for pol in POLICY_NAMES:
        print(run(pol,Config(seed=2,n_jobs=30,n_resources=4,instances=2,load=.8,horizon=200)))

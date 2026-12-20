#!/usr/bin/env python3
"""Exploratory workload-split tuning for four-factor victim scores.
Split is by workload configuration (never by run row). All outputs are explicitly exploratory.
"""
from __future__ import annotations
import csv, itertools, json
from pathlib import Path
from extended_simulator import Config, run

OUT=Path('weight_split_experiment'); OUT.mkdir(exist_ok=True)
# Weight vectors sum to one: (normalized rollback cost, history, priority, remaining-work)
GRID=[tuple(round(x/5,2) for x in vals) for vals in itertools.product(range(6), repeat=4) if sum(vals)==5]
TRAIN=[(3,.25,2),(3,.50,2),(5,.25,3),(5,.50,3),(3,.50,3),(5,.25,2)]
VALID=[(3,.80,2),(5,.80,3),(5,.50,4)]
TEST=[(5,1.00,4),(3,1.00,3),(8,.80,4),(5,.25,4)]
SEEDS=[11,22,33]
BASE=dict(n_jobs=45,instances=1,horizon=300,detection='immediate',victim_cap=3,max_victimisations=None)
def cfg(t,seed):
    nr,load,cl=t
    return Config(**BASE,n_resources=nr,load=load,cycle_length=cl,seed=seed)
def evaluate(weights, workloads, seeds, split):
    rows=[]
    for wi,w in enumerate(workloads):
        for seed in seeds:
            c=cfg(w,seed)
            r=run('tuned-weight',c)
            # add the selected vector after setting it in config (below)
            rows.append(r)
    return rows
# Train each candidate score on fixed training configs/seeds
train_scores=[]
for weights in GRID:
    values=[]
    for w in TRAIN:
        for seed in SEEDS:
            c=cfg(w,seed); c.custom_weights=weights
            values.append(run('tuned-weight',c))
    mean_lost=sum(x['wasted_work'] for x in values)/len(values)
    mean_tp=sum(x['throughput'] for x in values)/len(values)
    train_scores.append({'weights':weights,'mean_wasted_work':mean_lost,'mean_throughput':mean_tp,'runs':len(values)})
# Primary: minimum train wasted work. Tie-break: throughput, then deterministic lexicographic.
selected=min(train_scores,key=lambda x:(x['mean_wasted_work'],-x['mean_throughput'],x['weights']))
with open(OUT/'training_grid.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['weights','mean_wasted_work','mean_throughput','runs']);w.writeheader();w.writerows(train_scores)
# Validation is reported, not used to retune. Confirm the selected vector vs fixed score.
val=[]
for w in VALID:
  for seed in SEEDS:
    for policy,weights in [('tuned-weight',selected['weights']),('fixed-weight',None),('adaptive-runtime',None),('minimum-cost',None),('path-a',None)]:
      c=cfg(w,seed); c.custom_weights=weights
      val.append(run(policy,c))
with open(OUT/'validation_results.csv','w',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=val[0]);wr.writeheader();wr.writerows(val)
# Test split: no further tuning; paired workload/seed configurations, with unseen loads/resource/cycle combinations.
test=[]
policies=['tuned-weight','fixed-weight','adaptive-runtime','minimum-cost','path-a','innodb-inspired','small-case-oracle']
for w in TEST:
  for seed in [101,202,303,404,505]:
    for policy in policies:
      c=cfg(w,seed); c.custom_weights=selected['weights'] if policy=='tuned-weight' else None
      test.append(run(policy,c))
with open(OUT/'test_results.csv','w',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=test[0]);wr.writeheader();wr.writerows(test)
with open(OUT/'selected_weights.json','w') as f:
    json.dump({'selected_weights':selected['weights'],'train_selection_rule':'minimum mean wasted_work; throughput tie-break','train_summary':selected,'train_workloads':TRAIN,'validation_workloads':VALID,'test_workloads':TEST,'seed_sets':SEEDS+[101,202,303,404,505],'status':'exploratory; not confirmatory/preregistered'},f,indent=2)
print(f'Grid weights: {len(GRID)}; selected={selected["weights"]}; training mean wasted={selected["mean_wasted_work"]:.3f}; validation rows={len(val)}; test rows={len(test)}')

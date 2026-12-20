#!/usr/bin/env python3
"""Paired-policy analysis helpers: paired bootstrap CI, sign-flip test, Holm correction.
Use only after the confirmatory protocol and comparison family are frozen.
"""
import argparse, csv, random, math
from collections import defaultdict


def paired_bootstrap_ci(diffs, confidence=.95, draws=10000, seed=2026):
    if not diffs: raise ValueError('paired differences required')
    rng=random.Random(seed); n=len(diffs); means=[]
    for _ in range(draws): means.append(sum(diffs[rng.randrange(n)] for _ in range(n))/n)
    means.sort(); tail=(1-confidence)/2
    return means[int(tail*(draws-1))], means[int((1-tail)*(draws-1))]


def paired_signflip_p(diffs, draws=20000, seed=2026):
    if not diffs: raise ValueError('paired differences required')
    observed=abs(sum(diffs)/len(diffs)); rng=random.Random(seed); count=0
    for _ in range(draws):
        perm=abs(sum(x if rng.random()<.5 else -x for x in diffs)/len(diffs))
        count += perm >= observed
    return (count+1)/(draws+1)


def holm_adjust(pvalues):
    n=len(pvalues); order=sorted(range(n),key=lambda i:pvalues[i]); out=[0.]*n; running=0.
    for rank,i in enumerate(order):
        adj=min(1.,(n-rank)*pvalues[i]); running=max(running,adj); out[i]=running
    return out


def analyse_csv(path, policy_a, policy_b, metric, match_cols, higher_better=False, draws=10000, seed=2026):
    with open(path,newline='') as f: rows=list(csv.DictReader(f))
    grouped=defaultdict(dict)
    for row in rows:
        key=tuple(row[c] for c in match_cols)
        grouped[key][row['policy']]=float(row[metric])
    diffs=[]
    for k,pols in grouped.items():
        if policy_a in pols and policy_b in pols:
            d=pols[policy_a]-pols[policy_b]
            diffs.append(d if higher_better else -d) # positive means A improves over B
    if len(diffs)<2: raise ValueError(f'Need >=2 matched pairs; found {len(diffs)}')
    lo,hi=paired_bootstrap_ci(diffs,draws=draws,seed=seed)
    p=paired_signflip_p(diffs,draws=max(draws,20000),seed=seed)
    return {'policy_A':policy_a,'policy_B':policy_b,'metric':metric,'matched_pairs':len(diffs),
            'mean_improvement_A_vs_B':sum(diffs)/len(diffs),'ci95_low':lo,'ci95_high':hi,
            'paired_signflip_p':p,'direction':'higher_is_better' if higher_better else 'lower_is_better'}


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('csv'); ap.add_argument('--a',required=True); ap.add_argument('--b',required=True); ap.add_argument('--metric',required=True)
    ap.add_argument('--match-columns',default='seed,n_jobs,n_resources,instances,load,cycle_length,detection')
    ap.add_argument('--higher-better',action='store_true'); ap.add_argument('--draws',type=int,default=10000); ap.add_argument('--out',default='paired_analysis.csv')
    args=ap.parse_args(); cols=[x.strip() for x in args.match_columns.split(',')]
    result=analyse_csv(args.csv,args.a,args.b,args.metric,cols,args.higher_better,args.draws)
    with open(args.out,'w',newline='') as f: w=csv.DictWriter(f,fieldnames=result); w.writeheader(); w.writerow(result)
    print(result)
if __name__=='__main__': main()

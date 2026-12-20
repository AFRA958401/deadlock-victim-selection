"""Exploratory factorial sensitivity grid and workload-cluster bootstrap analysis.
Not a preregistered/confirmatory experiment; all generated results are synthetic.
"""
import argparse, csv, itertools, math, random
from extended_simulator import Config, POLICY_NAMES, run

POLICIES = ["minimum-cost", "lowest-priority", "minimum-history", "fixed-weight", "adaptive-runtime", "path-a", "path-a-strict", "random", "sqlserver-inspired", "innodb-inspired", "small-case-oracle", "wound-wait-proxy", "wait-die-proxy", "path-a-bounded"]
FACTORS = ["load", "n_resources", "instances", "detection", "cycle_length"]

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--seeds',type=int,default=5); ap.add_argument('--horizon',type=int,default=300); ap.add_argument('--jobs',type=int,default=45); ap.add_argument('--out',default='sensitivity_results.csv'); ap.add_argument('--stats',default='cluster_bootstrap_stats.csv'); ap.add_argument('--boot',type=int,default=3000); args=ap.parse_args()
    conditions=list(itertools.product([.4,.8,1.2],[3,5],[1,2],['immediate','periodic','timeout'],[2,3]))
    rows=[]
    for ci,cond in enumerate(conditions,1):
        load,nr,inst,det,cycle=cond
        for seed in range(1,args.seeds+1):
            cfg=Config(n_jobs=args.jobs,n_resources=nr,instances=inst,load=load,cycle_length=cycle,detection=det,seed=seed,horizon=args.horizon)
            for policy in POLICIES:
                r=run(policy,cfg); r['workload_cluster']=f'L{load}_R{nr}_I{inst}_{det}_C{cycle}'; rows.append(r)
        print(f'condition {ci}/{len(conditions)} complete',flush=True)
    with open(args.out,'w',newline='') as f: csv.DictWriter(f,fieldnames=rows[0].keys()).writeheader(); csv.DictWriter(f,fieldnames=rows[0].keys()).writerows(rows)
    # Cluster bootstrap: aggregate seed runs inside each workload condition first,
    # then resample independent condition clusters; paired policies per cluster.
    metric='wasted_work'; by={}
    for r in rows:
        key=(r['workload_cluster'],r['policy']); by.setdefault(key,[]).append(float(r[metric]))
    clusters=sorted({k[0] for k in by}); means={cl:{p:sum(by[(cl,p)])/len(by[(cl,p)]) for p in POLICIES} for cl in clusters}
    comparators=[p for p in POLICIES if p!='path-a']
    rng=random.Random(14027); out=[]
    for comp in comparators:
        diffs=[means[c]['path-a']-means[c][comp] for c in clusters]
        estimate=sum(diffs)/len(diffs)
        bs=[]
        for _ in range(args.boot):
            sample=[rng.choice(diffs) for _ in diffs]; bs.append(sum(sample)/len(sample))
        bs.sort(); lo=bs[int(.025*len(bs))]; hi=bs[min(len(bs)-1,int(.975*len(bs)))]
        # two-sided bootstrap sign probability, descriptive; no multiplicity adjustment
        p=min(1.0,2*min(sum(x<=0 for x in bs)/len(bs),sum(x>=0 for x in bs)/len(bs)))
        out.append(dict(policy='path-a',comparator=comp,metric=metric,n_clusters=len(clusters),mean_cluster_paired_difference=estimate,cluster_bootstrap_ci95_low=lo,cluster_bootstrap_ci95_high=hi,bootstrap_sign_p_unadjusted=p,interpretation='positive means Path A wastes more work; exploratory, synthetic only'))
    with open(args.stats,'w',newline='') as f: w=csv.DictWriter(f,fieldnames=out[0].keys());w.writeheader();w.writerows(out)
    print(f'Rows {len(rows)}; clusters {len(clusters)}; results {args.out}; stats {args.stats}')
if __name__=='__main__': main()

"""Run a smoke grid or expanded simulator grid; output CSV for analysis."""
import argparse,csv,itertools
from extended_simulator import Config, POLICY_NAMES, run
p=argparse.ArgumentParser(); p.add_argument('--smoke',action='store_true'); p.add_argument('--full',action='store_true'); p.add_argument('--out',default='expanded_results.csv'); a=p.parse_args()
if not (a.smoke or a.full): p.error('choose --smoke or --full')
if a.smoke:
 configs=[Config(n_jobs=60,n_resources=3,instances=1,load=3.0,cycle_length=3,detection=d,seed=s,horizon=200) for d in ['immediate','periodic','timeout'] for s in range(2)]
 policies=['minimum-cost','lowest-priority','minimum-history','fixed-weight','adaptive-runtime','path-a','random','sqlserver-inspired','innodb-inspired','small-case-oracle']
else:
 configs=[Config(n_jobs=n,n_resources=r,instances=i,load=l,cycle_length=c,detection=d,seed=s,horizon=500) for n,r,i,l,c,d,s in itertools.product([30,60],[3,5,8],[1,2,4],[.25,.5,.8,1.2],[2,3,4],['immediate','periodic','timeout'],range(10)) if c<=r]
 policies=POLICY_NAMES
rows=[]
for ix,c in enumerate(configs,1):
 for pol in policies: rows.append(run(pol,c))
 print(f'completed config {ix}/{len(configs)}')
with open(a.out,'w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
print(f'Wrote {len(rows)} rows to {a.out}')

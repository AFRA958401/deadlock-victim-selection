"""Small pilot runner. Pilot outputs are NOT confirmatory paper evidence.
Use --full only after preregistration, with the held-out workload split fixed.
"""
import argparse, csv
from simulation import run

parser=argparse.ArgumentParser()
parser.add_argument('--pilot',action='store_true',help='run a small smoke/pilot experiment')
parser.add_argument('--full',action='store_true',help='run all original workload configurations and 30 seeds')
args=parser.parse_args()
if not (args.pilot or args.full): parser.error('choose --pilot or --full')
configs=[(20,3,.2),(50,5,.5),(100,8,.8)] if args.pilot else [(n,r,c) for n in (20,50,100) for r in (3,5,8) for c in (.2,.5,.8)]
seeds=range(3) if args.pilot else range(30)
policies=['Adaptive','Fixed Weight','Lowest Priority','Minimum Cost','Minimum History','Youngest First','Path A']
rows=[]
for n,r,c in configs:
 for seed in seeds:
  for policy in policies:
   rows.append(run(policy,n,r,c,seed))
name='path_a_pilot_results.csv' if args.pilot else 'path_a_full_grid_results.csv'
with open(name,'w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
print(f'Wrote {len(rows)} rows to {name}. Pilot/full raw output only; analyse paired results before claims.')

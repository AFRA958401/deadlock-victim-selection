"""One-command regeneration of the exploratory clustered sensitivity outputs.

Usage: python reproduce_sensitivity_all.py [--seeds 3 --horizon 300 --jobs 45]
Outputs raw run data, paired cluster-bootstrap contrasts, and policy summary.
This is an exploratory synthetic experiment, not preregistered confirmation.
"""
import argparse, csv, subprocess, sys
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--seeds',type=int,default=3)
    ap.add_argument('--horizon',type=int,default=300)
    ap.add_argument('--jobs',type=int,default=45)
    ap.add_argument('--boot',type=int,default=1000)
    ap.add_argument('--prefix',default='sensitivity_bounded_patha_2026-11-27')
    a=ap.parse_args()
    raw=ROOT/f'{a.prefix}.csv'; stats=ROOT/f'cluster_bootstrap_{a.prefix}.csv'; summary=ROOT/f'policy_summary_{a.prefix}.csv'
    subprocess.run([sys.executable,str(ROOT/'run_clustered_sensitivity.py'),'--seeds',str(a.seeds),'--horizon',str(a.horizon),'--jobs',str(a.jobs),'--boot',str(a.boot),'--out',str(raw),'--stats',str(stats)],cwd=ROOT,check=True)
    rows=list(csv.DictReader(raw.open(newline='')))
    groups=defaultdict(list)
    for r in rows: groups[r['policy']].append(r)
    fields=['policy','n_runs','mean_wasted_work','mean_throughput','mean_terminated_per_run','mean_unresolved_checks','max_victimisations_observed','mean_high_priority_terminated','km_p99_estimable_fraction']
    with summary.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for p,rs in sorted(groups.items()):
            n=len(rs)
            w.writerow({'policy':p,'n_runs':n,'mean_wasted_work':sum(float(x['wasted_work']) for x in rs)/n,'mean_throughput':sum(float(x['throughput']) for x in rs)/n,'mean_terminated_per_run':sum(float(x['terminated']) for x in rs)/n,'mean_unresolved_checks':sum(float(x['unresolved_deadlock_checks']) for x in rs)/n,'max_victimisations_observed':max(int(float(x['max_victimisations'])) for x in rs),'mean_high_priority_terminated':sum(float(x['high_priority_terminated']) for x in rs)/n,'km_p99_estimable_fraction':sum(x['p99_latency_kaplan_meier'] not in ('','None') for x in rs)/n})
    print(f'Generated: {raw.name}, {stats.name}, {summary.name}')
if __name__=='__main__': main()

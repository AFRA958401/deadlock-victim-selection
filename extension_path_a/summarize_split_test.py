#!/usr/bin/env python3
"""Paired exploratory test-set summaries; no confirmatory claims."""
import csv
from paired_analysis import analyse_csv, holm_adjust
path='weight_split_experiment/test_results.csv'
comparisons=['fixed-weight','adaptive-runtime','path-a','minimum-cost','innodb-inspired','small-case-oracle']
res=[]
for b in comparisons:
 r=analyse_csv(path,'tuned-weight',b,'wasted_work', ['n_resources','load','cycle_length','seed'],higher_better=False,draws=20000,seed=9001)
 res.append(r)
# For metric wasted_work, analyse_csv's lower-is-better transform means positive improvement is B-A.
# Correct interpretation: A=tuned. Positive = tuned policy lower wasted work than comparator.
padj=holm_adjust([x['paired_signflip_p'] for x in res])
for x,p in zip(res,padj): x['holm_adjusted_p']=p
with open('weight_split_experiment/test_paired_statistics.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=res[0]);w.writeheader();w.writerows(res)
print('Comparison | paired mean improvement (positive=tuned lower waste) | 95% CI | raw p | Holm p')
for r in res: print(r['policy_B'],round(r['mean_improvement_A_vs_B'],3),(round(r['ci95_low'],3),round(r['ci95_high'],3)),round(r['paired_signflip_p'],4),round(r['holm_adjusted_p'],4))

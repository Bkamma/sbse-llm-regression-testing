"""Recompute per-instance outcomes and Holm-corrected exploratory comparisons."""
import csv
import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import median
from scipy.stats import mannwhitneyu

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input', default='results/prospective', help='Directory containing prospective runs.json')
root = Path(parser.parse_args().input)
data=json.loads((root/'runs.json').read_text(encoding='utf8'))
rows=[]
for instance in sorted({r['instance'] for r in data}):
    for left,right in [('nsga2','random'),('historical_seeded','nsga2')]:
        a=[r for r in data if r['instance']==instance and r['method']==left]
        b=[r for r in data if r['instance']==instance and r['method']==right]
        av=[r['actual_recall'] for r in a if r['actual_recall'] is not None]
        bv=[r['actual_recall'] for r in b if r['actual_recall'] is not None]
        if not av or not bv:
            continue
        rows.append({'instance':instance, 'first':left, 'second':right,
                     'median_recall_first':median(av), 'median_recall_second':median(bv),
                     'median_actual_cost_fraction_first':median(r['actual_cost_fraction'] for r in a),
                     'median_actual_cost_fraction_second':median(r['actual_cost_fraction'] for r in b),
                     'a12_first_greater':sum((x>y)+.5*(x==y) for x in av for y in bv)/(len(av)*len(bv)),
                     'p_unadjusted':float(mannwhitneyu(av,bv,alternative='two-sided').pvalue),
                     'heldout_regressions':a[0]['heldout_regressions']})
# Correction across the two comparisons and every evaluable held-out pair.
ranked=sorted(range(len(rows)),key=lambda i:rows[i]['p_unadjusted'])
max_adjusted=0.0
for rank,index in enumerate(ranked):
    max_adjusted=max(max_adjusted,min(1.0,(len(rows)-rank)*rows[index]['p_unadjusted']))
    rows[index]['p_holm_across_pairs_and_comparisons']=max_adjusted
with (root/'comparisons.csv').open('w',newline='',encoding='utf8') as stream:
    writer=csv.DictWriter(stream,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
for first,second in [('nsga2','random'),('historical_seeded','nsga2')]:
    group=[r for r in rows if r['first']==first and r['second']==second]
    print(first,'vs',second,'pairs',len(group),'A12 > 0.5',sum(r['a12_first_greater']>.5 for r in group),
          'Holm p < .05',sum(r['p_holm_across_pairs_and_comparisons']<.05 for r in group))

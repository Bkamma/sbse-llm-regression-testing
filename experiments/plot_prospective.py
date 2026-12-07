"""Plot held-out recall and observed cost for each chronological transition."""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import median
import matplotlib.pyplot as plt

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input', default='results/prospective', help='Directory containing prospective runs.json')
root = Path(parser.parse_args().input)
runs=json.loads((root/'runs.json').read_text(encoding='utf8'))
pairs=sorted({r['instance'] for r in runs if r['actual_recall'] is not None})
methods=[('random','Random'),('nsga2','NSGA-II'),('historical_seeded','Historical-risk seeded')]
fig, axes=plt.subplots(2,1,figsize=(12,8),sharex=True, constrained_layout=True)
for name,label in methods:
    grouped=defaultdict(list)
    for r in runs:
        if r['method']==name: grouped[r['instance']].append(r)
    axes[0].plot(range(len(pairs)),[median(r['actual_recall'] for r in grouped[p]) for p in pairs],marker='o',label=label)
    axes[1].plot(range(len(pairs)),[100*median(r['actual_cost_fraction'] for r in grouped[p]) for p in pairs],marker='o',label=label)
axes[0].set_ylabel('Median held-out recall')
axes[0].set_title('Prior-release selection evaluated on the next VP8 release')
axes[0].legend()
axes[1].set_ylabel('Median actual cost (% of full suite)')
axes[1].set_xticks(range(len(pairs)),[p.replace('__',' to ') for p in pairs],rotation=35,ha='right')
axes[1].set_xlabel('Held-out release pair with regressions')
fig.savefig(root/'heldout_recall_cost.png',dpi=160)

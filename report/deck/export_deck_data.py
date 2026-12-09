"""Collect everything the deck quotes into report/deck/deck_data.json (reads saved results only)."""
import csv, json
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[2]
S = ROOT / 'results/abstract_aligned_study'
F = json.loads((S / 'final_numbers.json').read_text())
rows = list(csv.DictReader(open(S / 'analysis/comparisons.csv', encoding='utf8')))
three = sorted(t for t, v in F['per_transition'].items() if v['training_regressions'] > 0)
heldout = sorted(t for t, v in F['per_transition'].items() if v['heldout_regressions'] > 0)


def contrast(a, b, metric, only=None, th=.05):
    out = []
    for r in rows:
        if float(r['threshold']) != th or r['metric'] != metric or {r['first'], r['second']} != {a, b}:
            continue
        if only and r['instance'] not in only:
            continue
        x = float(r['a12_first_better']); x = x if r['first'] == a else 1 - x
        out.append((x, float(r['p_holm'])))
    return {'n': len(out), 'better': sum(p < .05 and x > .5 for x, p in out), 'worse': sum(p < .05 and x < .5 for x, p in out),
            'a12': round(median(x for x, _ in out), 3) if out else None, 'test': next((r['test'] for r in rows if r['metric'] == metric and {r['first'], r['second']} == {a, b}), None)}


pairs = [('nsga2', 'random_search'), ('nsga2', 'coverage_greedy'), ('llm_seed_nsga2', 'nsga2'),
         ('matched_random_seed_nsga2', 'nsga2'), ('llm_seed_nsga2', 'matched_random_seed_nsga2'), ('interactive_llm_nsga2', 'llm_seed_nsga2')]
D = {'summary': F['summary'], 'convergence': F['convergence'], 'llm': F['llm'], 'run_counts': F['run_counts'],
     'per_transition': F['per_transition'], 'three_d': three, 'heldout_targets': heldout,
     'landscape': F['landscape']['landscape'], 'persistence': F['landscape']['persistence'],
     'contrasts': {f'{a}|{b}|{m}': contrast(a, b, m, three if m == 'hypervolume' else None) for a, b in pairs
                   for m in ('hypervolume', 'det_target_recall', 'target_recall', 'target_coverage', 'det_target_cost_fraction')},
     'holm_family': sum(1 for r in rows if float(r['threshold']) == .05 and r['metric'] == 'hypervolume'),
     'demo': (ROOT / 'results/live_demo_output.txt').read_text()}
pers = D['persistence']
D['persist_stats'] = {'both_total': sum(p['both'] for p in pers),
                      'faster_next_median': median(p['train_regressors_faster_next'] for p in pers if p['train_regressors_faster_next'] is not None),
                      'corr_negative': sum(p['corr'] < 0 for p in pers), 'n': len(pers)}
(Path(__file__).parent / 'deck_data.json').write_text(json.dumps(D, indent=1))
print(json.dumps({k: v for k, v in D['contrasts'].items() if 'hypervolume' in k or 'det_target_recall' in k}, indent=0))
print(D['persist_stats'])

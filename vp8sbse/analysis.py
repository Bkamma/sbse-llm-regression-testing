"""Reproducible analysis of saved VP8 multi-objective search runs.

Input: one JSON object per file with method, instance, seed, front and history.
Each front point has recall, coverage and cost; history entries have evaluations
and front. Optional fields are threshold, elapsed_seconds and cost_upper_bound.
Cost bounds must be identical within an instance; otherwise a pooled observed
bound is used and recorded. Null recall marks an ineligible hypervolume run.
"""
from __future__ import annotations

import csv
from bisect import bisect_right
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median


def nondominated(points):
    """Return unique non-dominated three-dimensional minimization points."""
    ordered = sorted(set(tuple(float(x) for x in p) for p in points))
    # Sorted first coordinates mean a prior point dominates exactly when the
    # best prior z among points with y <= this y is no larger than this z.
    ys, zs, result = [], [], []
    for x, y, z in ordered:
        index = bisect_right(ys, y)
        if index and zs[index - 1] <= z:
            continue
        while index < len(ys) and zs[index] >= z:
            del ys[index]
            del zs[index]
        ys.insert(index, y)
        zs.insert(index, z)
        result.append((x, y, z))
    return result


def hypervolume(points, reference=(1.01, 1.01, 1.01)):
    """Exact three-objective dominated hypervolume in minimization space."""
    points = nondominated([p for p in points if all(a <= b for a, b in zip(p, reference))])
    xs = sorted({p[0] for p in points} | {reference[0]})
    volume = 0.0
    for i in range(len(xs) - 1):
        x = xs[i]
        yz = [p[1:] for p in points if p[0] <= x]
        ys = sorted({p[0] for p in yz} | {reference[1]})
        area = 0.0
        for j in range(len(ys) - 1):
            zs = [z for y, z in yz if y <= ys[j]]
            if zs:
                area += (ys[j + 1] - ys[j]) * (reference[2] - min(zs))
        volume += (xs[i + 1] - x) * area
    return volume


def igd(front, reference_front):
    if not front or not reference_front:
        return math.nan
    return mean(min(math.dist(p, q) for p in front) for q in reference_front)


def a12(first, second):
    """Probability first exceeds second, with ties counting one half."""
    if not first or not second:
        return math.nan
    return sum((x > y) + 0.5 * (x == y) for x in first for y in second) / (len(first) * len(second))


def _front(raw, scale):
    result = []
    for point in raw:
        recall, coverage, cost = point.get('recall'), point.get('coverage'), point.get('cost')
        if recall is None or coverage is None or cost is None:
            continue
        values = tuple(float(x) for x in (recall, coverage, cost))
        if not all(math.isfinite(x) for x in values):
            continue
        if not 0 <= values[0] <= 1 or not 0 <= values[1] <= 1 or not 0 <= values[2] <= scale:
            raise ValueError(f'Objective outside normalization bounds: {point}, cost bound {scale}')
        result.append((1 - values[0], 1 - values[1], values[2] / scale))
    return nondominated(result)


def _write_csv(path, rows, fields):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def analyze(input_dir, output_dir):
    """Regenerate metrics, statistics, and charts from saved JSON run files."""
    from scipy.stats import mannwhitneyu
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    input_dir, output_dir = Path(input_dir), Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    runs = []
    for path in sorted(input_dir.rglob('*.json')):
        with path.open(encoding='utf-8') as stream:
            value = json.load(stream)
        if isinstance(value, dict) and {'method', 'instance', 'seed', 'front'} <= value.keys():
            # Suite indices are kept on disk, but are not needed by front metrics.
            value.pop('review', None)
            for point in value['front']:
                point.pop('suite', None)
            for snapshot in value.get('history', []):
                for point in snapshot.get('front', []):
                    point.pop('suite', None)
            runs.append(value)
    if not runs:
        raise ValueError(f'No valid run JSON files in {input_dir}')

    groups = defaultdict(list)
    for run in runs:
        groups[(str(run['instance']), str(run.get('threshold', 0.05)))].append(run)

    metrics, comparisons, bounds_info = [], [], []
    for (instance, threshold), group in sorted(groups.items()):
        specified = {float(r['cost_upper_bound']) for r in group if r.get('cost_upper_bound') is not None}
        if len(specified) > 1 or (specified and any(r.get('cost_upper_bound') is None for r in group)):
            raise ValueError(f'Inconsistent cost_upper_bound for {instance}, threshold {threshold}')
        all_points = [p for run in group for p in run['front']]
        all_points += [p for run in group for h in run.get('history', []) for p in h.get('front', [])]
        observed = max((float(p['cost']) for p in all_points if p.get('cost') is not None), default=0.0)
        scale = next(iter(specified)) if specified else observed
        if scale <= 0:
            scale = 1.0
        bounds_info.append({'instance': instance, 'threshold': threshold, 'cost_upper_bound': scale,
                            'source': 'instance bound' if specified else 'pooled observed maximum'})
        fronts = [_front(run['front'], scale) for run in group]
        reference_front = nondominated([p for front in fronts for p in front])
        by_method = defaultdict(list)
        by_preference = defaultdict(list)
        for run, front in zip(group, fronts):
            row = {'instance': instance, 'threshold': threshold, 'method': run['method'], 'seed': run['seed'],
                   'hypervolume': hypervolume(front) if front else math.nan,
                   'igd': igd(front, reference_front), 'elapsed_seconds': run.get('elapsed_seconds'),
                   'front_size': len(front)}
            raw_front = run['front']
            valid_recall = [float(p['recall']) for p in raw_front if p.get('recall') is not None and math.isfinite(float(p['recall']))]
            row['max_recall'] = max(valid_recall) if valid_recall else None
            row['max_coverage'] = max((float(p['coverage']) for p in raw_front), default=None)
            row['min_cost'] = min((float(p['cost']) for p in raw_front), default=None)
            row['max_severity'] = max((float(p.get('severity', 0)) for p in raw_front), default=None)
            pref = run.get('evaluation_preference')
            if pref and valid_recall:
                feasible = [p for p in raw_front if p.get('recall') is not None and float(p['cost']) <= float(pref['max_cost'])]
                weight_sum = float(pref['recall_weight']) + float(pref['coverage_weight'])
                row['preference_satisfaction'] = max((
                    (float(pref['recall_weight']) * float(p['recall']) + float(pref['coverage_weight']) * float(p['coverage'])) / weight_sum
                    for p in feasible), default=0.0) if weight_sum > 0 else None
            else:
                row['preference_satisfaction'] = None
            metrics.append(row)
            if row['preference_satisfaction'] is not None:
                by_preference[str(run['method'])].append(row['preference_satisfaction'])
            if front:
                by_method[str(run['method'])].append(row['hypervolume'])
        methods = sorted(by_method)
        group_comparisons = []
        for metric_name, samples in (('hypervolume', by_method), ('preference_satisfaction', by_preference)):
            metric_methods = sorted(samples)
            current = []
            for i, first in enumerate(metric_methods):
                for second in metric_methods[i + 1:]:
                    x, y = samples[first], samples[second]
                    p = float(mannwhitneyu(x, y, alternative='two-sided', method='auto').pvalue)
                    current.append({'instance': instance, 'threshold': threshold, 'metric': metric_name,
                                    'first': first, 'second': second, 'n_first': len(x), 'n_second': len(y),
                                    'p_value': p, 'a12_first_greater': a12(x, y)})
            # Holm correction across pairwise tests for this metric and instance.
            adjusted = 0.0
            for i, row in enumerate(sorted(current, key=lambda row: row['p_value'])):
                adjusted = max(adjusted, min(1.0, (len(current) - i) * row['p_value']))
                row['p_holm'] = adjusted
            group_comparisons.extend(current)
        comparisons.extend(group_comparisons)

        # Curves use front snapshots already saved by the search, never reconstructed scores.
        series = defaultdict(lambda: defaultdict(list))
        for run in group:
            for snapshot in run.get('history', []):
                front = _front(snapshot.get('front', []), scale)
                if front:
                    series[str(run['method'])][int(snapshot['evaluations'])].append(hypervolume(front))
        if series:
            fig, ax = plt.subplots(figsize=(8, 4.5))
            for method, steps in sorted(series.items()):
                xs = sorted(steps)
                ax.plot(xs, [median(steps[x]) for x in xs], label=method)
            ax.set(xlabel='Objective evaluations', ylabel='Median hypervolume', title=f'{instance} (threshold {threshold})')
            ax.legend(fontsize='small')
            fig.tight_layout()
            safe = ''.join(c if c.isalnum() or c in '-_.' else '_' for c in f'{instance}_{threshold}')
            fig.savefig(output_dir / f'convergence_{safe}.png', dpi=160)
            plt.close(fig)
        if by_method:
            fig, ax = plt.subplots(figsize=(8, 4.5))
            ax.boxplot([by_method[m] for m in methods], tick_labels=methods, showmeans=True)
            ax.set(ylabel='Final hypervolume', title=f'{instance} (threshold {threshold})')
            ax.tick_params(axis='x', labelrotation=20)
            fig.tight_layout()
            safe = ''.join(c if c.isalnum() or c in '-_.' else '_' for c in f'{instance}_{threshold}')
            fig.savefig(output_dir / f'comparison_{safe}.png', dpi=160)
            plt.close(fig)

    _write_csv(output_dir / 'run_metrics.csv', metrics, ['instance', 'threshold', 'method', 'seed', 'hypervolume', 'igd', 'elapsed_seconds', 'front_size', 'max_recall', 'max_coverage', 'min_cost', 'max_severity', 'preference_satisfaction'])
    _write_csv(output_dir / 'comparisons.csv', comparisons, ['instance', 'threshold', 'metric', 'first', 'second', 'n_first', 'n_second', 'p_value', 'p_holm', 'a12_first_greater'])
    _write_csv(output_dir / 'normalization.csv', bounds_info, ['instance', 'threshold', 'cost_upper_bound', 'source'])
    return {'runs': len(runs), 'groups': len(groups), 'output_dir': str(output_dir)}

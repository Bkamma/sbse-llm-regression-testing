"""Analyze both recorded experiment matrices without duplicating run data."""
import argparse
import csv
from collections import defaultdict
from scipy.stats import wilcoxon
import os
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from vp8sbse.analysis import analyze


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', default='results/non_llm_main')
    parser.add_argument('--llm', default='results/llm_main')
    parser.add_argument('--output', default='results/combined_analysis')
    args = parser.parse_args()
    # Hard links avoid duplicating hundreds of megabytes of run logs.
    # Place the temporary directory on the same volume as the input files.
    with TemporaryDirectory(prefix='vp8-analysis-', dir=Path(args.output).resolve().parent) as temp:
        temporary = Path(temp)
        for source in (Path(args.baseline), Path(args.llm)):
            manifest = json.loads((source / 'batch_manifest.json').read_text(encoding='utf-8'))
            files = list(source.glob('v*.json'))
            if manifest.get('failures') or len(files) != manifest['completed']:
                raise ValueError(f'Incomplete experiment batch: {source}')
            for path in files:
                os.link(path.resolve(), temporary / path.name)
        print(analyze(temporary, args.output), flush=True)
    # Interactive and seeded use identical run seeds and starting populations.
    # Paired signed-rank is a sensitivity analysis alongside the main U tests.
    metrics = Path(args.output) / 'run_metrics.csv'
    groups = defaultdict(dict)
    with metrics.open(newline='', encoding='utf-8') as stream:
        for row in csv.DictReader(stream):
            if row['method'] in ('seeded', 'interactive'):
                groups[(row['instance'], row['threshold'])][(row['method'], row['seed'])] = row
    rows = []
    for (instance, threshold), runs in sorted(groups.items()):
        for metric in ('hypervolume', 'preference_satisfaction'):
            pairs = [(float(v[metric]), float(runs[('seeded', seed)][metric]))
                     for (method, seed), v in runs.items()
                     if method == 'interactive' and ('seeded', seed) in runs
                     and v[metric] not in ('', 'nan')
                     and runs[('seeded', seed)][metric] not in ('', 'nan')]
            if not pairs:
                continue
            differences = [a - b for a, b in pairs]
            result = wilcoxon(differences, zero_method='pratt', alternative='two-sided', method='auto') if any(differences) else None
            rows.append({'instance': instance, 'threshold': threshold, 'metric': metric,
                         'n_pairs': len(pairs), 'ties': differences.count(0.0),
                         'median_difference_interactive_minus_seeded': __import__('statistics').median(differences),
                         'p_value': float(result.pvalue) if result else 1.0})
    with (Path(args.output) / 'paired_sensitivity.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=['instance', 'threshold', 'metric', 'n_pairs', 'ties',
            'median_difference_interactive_minus_seeded', 'p_value'])
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()

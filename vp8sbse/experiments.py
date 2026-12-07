"""Run and persist reproducible experiment batches from JSON configuration."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .data import available_pairs, load_instance
from .fitness import Fitness
from .search import run_search


def run_batch(config_path, output_dir, progress=None):
    """Run the matrix in a JSON config; each completed run is saved immediately.

    Config keys: data_dir, pairs ('all' or [[old,new], ...]), methods,
    seeds, thresholds, budget, population_size, mutation_rate (optional),
    seed_files (mapping old__new to cache path), and preference (weights and
    max_cost_fraction). Paths are resolved relative to the config file.
    """
    config_path = Path(config_path).resolve()
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    config = json.loads(config_path.read_text(encoding='utf-8'))

    def resolve(value):
        path = Path(value)
        return path if path.is_absolute() else config_path.parent / path

    data_dir = resolve(config['data_dir'])
    pairs = available_pairs(data_dir) if config.get('pairs', 'all') == 'all' else config['pairs']
    methods = config['methods']
    seeds = config['seeds']
    thresholds = config.get('thresholds', [0.05])
    budget = int(config['budget'])
    population_size = int(config.get('population_size', 40))
    failures = []
    completed = 0
    # Validate all caches before starting any costly batch work.
    if any(m in ('seeded', 'interactive') for m in methods):
        missing = [f'{a}__{b}' for a, b in pairs if f'{a}__{b}' not in config.get('seed_files', {})]
        if missing:
            raise ValueError(f'Missing LLM seed caches for release pairs: {missing}')
    for old, new in pairs:
        pair_id = f'{old}__{new}'
        for threshold in thresholds:
            instance = load_instance(data_dir, old, new, float(threshold))
            evaluator = Fitness(instance)
            cost_bound = float(instance.new_runtime.sum())
            seed_suites = None
            if any(m in ('seeded', 'interactive') for m in methods):
                from .llm import load_seeds
                seed_suites = load_seeds(instance, resolve(config['seed_files'][pair_id]))
                seed_suites = [list(map(int, suite)) for suite in seed_suites]
            preference_cfg = config.get('preference', {})
            preference = {'max_cost': cost_bound * float(preference_cfg.get('max_cost_fraction', 0.1)),
                          'recall_weight': float(preference_cfg.get('recall_weight', 2.0)),
                          'coverage_weight': float(preference_cfg.get('coverage_weight', 1.0))}
            for method in methods:
                method_seeds = seeds[:1] if method == 'greedy' else seeds
                for seed in method_seeds:
                    filename = f'{pair_id}_t{float(threshold):.6g}_{method}_s{seed}.json'
                    target = output_dir / filename
                    if target.exists():
                        raise FileExistsError(f'Run output already exists: {target}; choose a fresh output directory')
                    if progress:
                        progress(f'Starting {filename}')
                    try:
                        result = run_search(method, evaluator, instance.n, budget, int(seed),
                                            population_size=population_size,
                                            mutation_rate=config.get('mutation_rate'),
                                            seed_suites=seed_suites if method in ('seeded', 'interactive') else None,
                                            preference=preference if method == 'interactive' else None)
                        result.update({'instance': pair_id, 'threshold': float(threshold),
                                       'cost_upper_bound': cost_bound, 'budget': budget,
                                       'population_size': population_size,
                                       'mutation_rate': config.get('mutation_rate'),
                                       'regressions_in_instance': evaluator.regression_count,
                                       'evaluation_preference': preference})
                        temporary = target.with_suffix('.json.tmp')
                        temporary.write_text(json.dumps(result, separators=(',', ':'), allow_nan=False), encoding='utf-8')
                        os.replace(temporary, target)
                        completed += 1
                    except Exception as exc:
                        failures.append({'run': filename, 'error': f'{type(exc).__name__}: {exc}'})
                        if progress:
                            progress(f'FAILED {filename}: {exc}')
    (output_dir / 'batch_manifest.json').write_text(json.dumps({'config': config, 'completed': completed,
                                                                  'failures': failures}, indent=2), encoding='utf-8')
    if failures:
        raise RuntimeError(f'{len(failures)} runs failed; see {output_dir / "batch_manifest.json"}')
    return {'completed': completed, 'output_dir': str(output_dir)}

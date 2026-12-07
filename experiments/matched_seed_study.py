"""Reproduce a matched-seed retrospective VP8 study.

Prompts contain the preceding transition's runtime changes, never target-release
measurements. Candidate eligibility uses the retrospective target intersection.
Each LLM response is matched by random and pair-coverage seeds with exactly the
same pool and suite cardinalities. Results remain retrospective because target
measurements are the search fitness. API calls are cached before search runs.
"""
from __future__ import annotations

import csv
import json
import os
import time
from pathlib import Path
from statistics import median

import numpy as np
from dotenv import load_dotenv
from openai import OpenAI
from scipy.stats import mannwhitneyu

from vp8sbse.analysis import _front, a12, hypervolume
from vp8sbse.data import available_pairs, load_instance
from vp8sbse.fitness import Fitness
from vp8sbse.search import run_search

DATA = 'data/VP8'
ROOT = Path('results/matched_seed_study')
PAIRS = [('v0.9.5', 'v0.9.6'), ('v1.3.0', 'v1.4.0'), ('v1.5.0', 'v1.6.1')]
REPLICATES = 3
SEEDS = range(101, 111)
BUDGET = 400
POPULATION = 40
MUTATION = .0004
SIZES = [4, 6, 8, 10, 12, 14, 16, 20]


def context(old, new):
    pairs = available_pairs(DATA)
    index = pairs.index((old, new))
    previous, _ = pairs[index - 1]
    instance = load_instance(DATA, old, new)
    history = load_instance(DATA, previous, old)
    historic = {key: i for i, key in enumerate(history.configuration_ids)}
    rt = instance.feature_names.index('rtQuality')
    two_pass = instance.feature_names.index('twoPass')
    eligible = [i for i, key in enumerate(instance.configuration_ids)
                if key in historic and not (instance.features[i, rt] and instance.features[i, two_pass])]
    rng = np.random.default_rng(98201 + index)
    pool = sorted(rng.choice(eligible, size=min(128, len(eligible)), replace=False).tolist())
    candidates = []
    for i in pool:
        h = historic[instance.configuration_ids[i]]
        candidates.append({'index': i,
                           'features': {name: int(value) for name, value in zip(instance.feature_names, instance.features[i])},
                           'past_relative_runtime_change': round(float(history.new_runtime[h] / history.old_runtime[h] - 1), 5),
                           'most_recent_runtime_source_units': float(history.new_runtime[h])})
    return instance, previous, pool, candidates


def get_llm_suites(instance, previous, pool, candidates, replicate):
    cache = ROOT / 'seeds' / f'{instance.pair[0]}__{instance.pair[1]}_response{replicate}.json'
    if cache.exists():
        record = json.loads(cache.read_text(encoding='utf-8'))
        return record['suites']
    load_dotenv()
    model = os.environ.get('OPENAI_MODEL')
    if not os.environ.get('OPENAI_API_KEY') or not model:
        raise RuntimeError('OPENAI_API_KEY and OPENAI_MODEL must be set in the ignored .env')
    prompt = ('Select eight diverse VP8 regression test suites using the candidates below. '
              f'Their sizes must be exactly {SIZES} in this order. '
              'Use indices from the provided list, no repeats within a suite. '
              'Historical change compares previous release ' + previous + ' to current release ' + instance.pair[0] +
              '. It is known before the target release. Focus on useful, diverse configuration coverage and '
              'possible regression risk. The target release outcomes are unknown. Return JSON with suites.\n'
              + json.dumps(candidates, separators=(',', ':')))
    start = time.perf_counter()
    response = OpenAI().responses.create(model=model, input=prompt,
        text={'format': {'type': 'json_schema', 'name': 'vp8_seed_suites', 'strict': True,
                         'schema': {'type':'object', 'properties':{'suites':{'type':'array','items':{'type':'array','items':{'type':'integer'}}}},
                                    'required':['suites'], 'additionalProperties':False}}})
    elapsed = time.perf_counter() - start
    raw = response.output_text
    suites = json.loads(raw)['suites']
    if len(suites) != len(SIZES) or any(len(suite) != size or len(set(suite)) != size or
                                         any(type(i) is not int or i not in pool for i in suite)
                                         for suite, size in zip(suites, SIZES)):
        raise ValueError(f'Invalid LLM response for {instance.pair} response {replicate}: {raw[:300]}')
    record = {'pair': instance.pair, 'history_pair':[previous, instance.pair[0]], 'model':model,
              'response_model':response.model, 'replicate':replicate, 'prompt':prompt, 'response':raw,
              'elapsed_seconds':elapsed, 'suites':suites}
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(record, indent=2), encoding='utf-8')
    return suites


def random_and_coverage(instance, pool, llm_suites, replicate):
    rng = np.random.default_rng(3000 + replicate)
    packed = Fitness(instance).packed_pairs[pool]
    random_suites, coverage_suites = [], []
    for suite in llm_suites:
        size = len(suite)
        random_suites.append(sorted(rng.choice(pool, size=size, replace=False).tolist()))
        # Random first candidate encourages a diverse set of initial suites.
        first = int(rng.integers(len(pool)))
        chosen = [first]
        covered = packed[first].copy()
        remaining = set(range(len(pool))) - {first}
        while len(chosen) < size:
            candidates = np.array(sorted(remaining))
            gains = np.unpackbits(np.bitwise_or(packed[candidates], covered), axis=1).sum(axis=1)
            best = candidates[gains == gains.max()]
            next_index = int(rng.choice(best))
            chosen.append(next_index)
            covered |= packed[next_index]
            remaining.remove(next_index)
        coverage_suites.append(sorted(pool[i] for i in chosen))
    return random_suites, coverage_suites


def masks(instance, suites):
    out=[]
    for suite in suites:
        mask=[0] * instance.n
        for index in suite:
            mask[index] = 1
        out.append(mask)
    return out


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    print('Preparing historical-context LLM response caches', flush=True)
    for old, new in PAIRS:
        instance, previous, pool, candidates = context(old, new)
        for replicate in range(REPLICATES):
            print(f'Preparing {old} -> {new}, response {replicate}', flush=True)
            get_llm_suites(instance, previous, pool, candidates, replicate)
    print('Starting matched search experiments', flush=True)
    rows=[]
    for old, new in PAIRS:
        instance, previous, pool, candidates = context(old, new)
        fitness = Fitness(instance)
        cost_bound = float(instance.new_runtime.sum())
        for replicate in range(REPLICATES):
            llm = get_llm_suites(instance, previous, pool, candidates, replicate)
            random_seeds, coverage_seeds = random_and_coverage(instance, pool, llm, replicate)
            conditions={'llm':llm, 'matched_random':random_seeds, 'matched_coverage':coverage_seeds}
            metadata={'pair': instance.pair, 'history_pair':[previous,old], 'candidate_indices':pool,
                      'suite_sizes':SIZES, 'replicate':replicate, 'conditions':conditions}
            (ROOT / 'seeds' / f'{old}__{new}_matched{replicate}.json').write_text(json.dumps(metadata, indent=2),encoding='utf8')
            for condition, suites in conditions.items():
                seed_masks=masks(instance, suites)
                for seed in SEEDS:
                    path=ROOT/'runs'/f'{old}__{new}_{condition}_r{replicate}_s{seed}.json'
                    path.parent.mkdir(parents=True,exist_ok=True)
                    if path.exists():
                        result=json.loads(path.read_text(encoding='utf8'))
                    else:
                        result=run_search('seeded',fitness,instance.n,BUDGET,seed,population_size=POPULATION,
                                          mutation_rate=MUTATION,seed_suites=seed_masks)
                        result.update(instance=f'{old}__{new}', seed_condition=condition, llm_response=replicate,
                                      cost_upper_bound=cost_bound, threshold=.05, budget=BUDGET)
                        path.write_text(json.dumps(result, separators=(',', ':'), allow_nan=False),encoding='utf8')
                    value=hypervolume(_front(result['front'],cost_bound)) if fitness.regression_count else None
                    rows.append({'pair':f'{old}__{new}', 'replicate':replicate, 'seed_condition':condition,
                                 'seed':seed,'hypervolume':value,'elapsed_seconds':result['elapsed_seconds']})
            print(f'Completed {old} -> {new}, response {replicate}', flush=True)
    with (ROOT/'run_metrics.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    comparisons=[]
    for pair in [f'{a}__{b}' for a,b in PAIRS]:
        for replicate in range(REPLICATES):
            def get(name):
                return [r['hypervolume'] for r in rows if r['pair']==pair and r['replicate']==replicate and r['seed_condition']==name and r['hypervolume'] is not None]
            llm=get('llm')
            for other in ('matched_random','matched_coverage'):
                comparison=get(other)
                if not llm or not comparison: continue
                comparisons.append({'pair':pair,'replicate':replicate,'comparison':other,'llm_median_hv':median(llm),
                                    'other_median_hv':median(comparison),'a12_llm_greater':a12(llm,comparison),
                                    'p_unadjusted':mannwhitneyu(llm,comparison,alternative='two-sided').pvalue})
    with (ROOT/'comparisons.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.DictWriter(f,fieldnames=list(comparisons[0]));writer.writeheader();writer.writerows(comparisons)
    print(f'Finished {len(rows)} runs; {ROOT}',flush=True)


if __name__ == '__main__':
    main()

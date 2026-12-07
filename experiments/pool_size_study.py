"""Compare LLM seed-pool sizes using only pre-target information.

Candidate pools affect initialization only. All searches may mutate any eligible
configuration. One model response per pool/pair is cached and shared by ten runs.
"""
import argparse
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

from vp8sbse.data import available_pairs, load_instance
from vp8sbse.fitness import Fitness
from vp8sbse.search import run_search
from vp8sbse.analysis import a12
from experiments.prospective import uniformly_exclude_misrecorded, choose_point

DATA = 'data/VP8'
ROOT = Path('results/pool_size_study')
SEED_ROOT = None
TARGETS = [('v0.9.5','v0.9.6'), ('v1.3.0','v1.4.0'), ('v1.5.0','v1.6.1')]
SIZES = [4, 8, 12, 16, 24, 32, 48, 64]
POOLS = [128, 512, 'all']
SEARCH_SEEDS = list(range(301,311))
BUDGET = 400


def get_cache(train, pair, pool, label):
    path = (SEED_ROOT or ROOT / 'seeds') / f'{pair}_{label}.json'
    if path.exists():
        return json.loads(path.read_text(encoding='utf8'))
    if SEED_ROOT is not None:
        raise FileNotFoundError(f'Missing seed cache: {path}')
    load_dotenv()
    model = os.getenv('OPENAI_MODEL')
    if not model or not os.getenv('OPENAI_API_KEY'):
        raise RuntimeError('Set OPENAI_MODEL and OPENAI_API_KEY in .env')
    preparation_start = time.perf_counter()
    changes = train.new_runtime / train.old_runtime - 1
    # Binary features are transmitted compactly, with their ordered names separately.
    candidates = [[i, ''.join(map(str, train.features[i].tolist())),
                   round(float(changes[i]), 5), round(float(train.new_runtime[i]), 3)] for i in pool]
    prompt = ('Select eight diverse test suites of sizes ' + str(SIZES) +
              ' in that order from the candidate indices below. Each index may occur once per suite. '
              'Use historical runtime change and most recent runtime to balance test diversity, risk and cost. '
              'Historical data predate the target release. Target outcomes are unavailable. '
              'Return JSON with a suites array. Each row is [index, binary feature string, '
              'historical relative runtime change, latest measured runtime]. Feature-string column order: '
              + json.dumps(train.feature_names, separators=(',', ':')) + '\nRows: '
              + json.dumps(candidates, separators=(',', ':')))
    schema = {'type':'object','properties':{'suites':{'type':'array','items':{'type':'array','items':{'type':'integer'}}}},
              'required':['suites'],'additionalProperties':False}
    preparation_seconds = time.perf_counter() - preparation_start
    start = time.perf_counter()
    response = OpenAI().responses.create(model=model, input=prompt,
        text={'format':{'type':'json_schema','name':'candidate_suites','strict':True,'schema':schema}})
    elapsed = time.perf_counter() - start
    suites = json.loads(response.output_text)['suites']
    allowed = set(pool)
    # Repair invalid or incomplete suggestions reproducibly, recording every change.
    # This prevents silently treating a malformed response as an untouched LLM seed.
    repair_rng = np.random.default_rng(411 + int(label == 'all') + len(pool))
    repaired = []
    repair_details = []
    changes_count = 0
    for index, size in enumerate(SIZES):
        proposed = suites[index] if index < len(suites) and isinstance(suites[index], list) else []
        accepted = []
        for value in proposed:
            if type(value) is int and value in allowed and value not in accepted and len(accepted) < size:
                accepted.append(value)
        missing = size - len(accepted)
        repair_details.append({'suite_size': size, 'llm_retained': len(accepted), 'random_fill': missing})
        if missing:
            remaining = sorted(allowed - set(accepted))
            accepted.extend(repair_rng.choice(remaining, size=missing, replace=False).tolist())
        changes_count += int(accepted != proposed)
        repaired.append(accepted)
    suites = repaired
    validation_seconds = time.perf_counter() - start - elapsed
    usage = response.usage.model_dump() if response.usage else {}
    record = {'pair': pair, 'pool_size':len(pool), 'candidate_indices':pool, 'model':model,
              'response_model':response.model, 'prompt':prompt, 'response':response.output_text,
              'usage':usage, 'api_elapsed_seconds':elapsed, 'preparation_seconds':preparation_seconds, 'validation_seconds':validation_seconds, 'repaired_suite_count':changes_count, 'repair_details':repair_details, 'retained_total':sum(v['llm_retained'] for v in repair_details), 'random_fill_total':sum(v['random_fill'] for v in repair_details), 'suites':suites}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, separators=(',', ':')), encoding='utf8')
    return record


def controls(train, pool, rng_seed):
    rng = np.random.default_rng(rng_seed)
    packed = Fitness(train).packed_pairs[pool]
    random_suites, coverage_suites = [], []
    for size in SIZES:
        random_suites.append(sorted(rng.choice(pool, size=size, replace=False).tolist()))
        selected = [int(rng.integers(len(pool)))]
        covered = packed[selected[0]].copy()
        remaining = set(range(len(pool))) - set(selected)
        while len(selected) < size:
            indices = np.asarray(sorted(remaining))
            gains = np.unpackbits(np.bitwise_or(packed[indices], covered), axis=1).sum(axis=1)
            best = indices[gains == gains.max()]
            chosen = int(rng.choice(best))
            selected.append(chosen)
            covered |= packed[chosen]
            remaining.remove(chosen)
        coverage_suites.append(sorted(pool[i] for i in selected))
    return random_suites, coverage_suites


def masks(n, suites):
    result = []
    for suite in suites:
        bits = [0] * n
        for i in suite:
            bits[i] = 1
        result.append(bits)
    return result


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    results_path = ROOT / 'runs.json'
    if results_path.exists():
        raise FileExistsError(f'Refusing to overwrite {results_path}')
    pairs = available_pairs(DATA)
    rows = []
    for target in TARGETS:
        target_index = pairs.index(target)
        previous = pairs[target_index-1]
        train = uniformly_exclude_misrecorded(load_instance(DATA, *previous, .05))
        fitness = Fitness(train)
        cap = .10 * float(train.new_runtime.sum())
        pair_id = '__'.join(target)
        rng = np.random.default_rng(8742 + target_index)
        order = rng.permutation(train.n).tolist()
        cache_by_pool, controls_by_pool = {}, {}
        for p in POOLS:
            label = str(p)
            pool = sorted(order[:p] if p != 'all' else order)
            print(f'LLM {pair_id}, pool {label}, candidates {len(pool)}', flush=True)
            cache = get_cache(train, pair_id, pool, label)
            cache_by_pool[label] = cache
            controls_by_pool[label] = controls(train, pool, 9100+target_index)
        locked = []
        for seed in SEARCH_SEEDS:
            conditions = [('nsga2', None, None, None)]
            for label in map(str, POOLS):
                cache = cache_by_pool[label]
                random_suites, coverage_suites = controls_by_pool[label]
                conditions.extend([('llm',label,cache['suites'],cache),
                                   ('matched_random',label,random_suites,None),
                                   ('matched_coverage',label,coverage_suites,None)])
            for condition, label, suites, cache in conditions:
                start=time.perf_counter()
                result = run_search('nsga2' if condition == 'nsga2' else 'seeded', fitness,
                    train.n, BUDGET, seed, population_size=40, mutation_rate=.0004,
                    seed_suites=None if suites is None else masks(train.n,suites))
                selected=choose_point(result['front'],cap)
                search_seconds=time.perf_counter()-start
                locked.append({'instance':pair_id, 'training_pair':'__'.join(previous),
                    'method':condition, 'pool':label, 'seed':seed, 'budget':BUDGET,
                    'selected_ids':[train.configuration_ids[i] for i in selected['suite']],
                    'estimated_cost':selected['cost'], 'estimated_recall':selected['recall'],
                    'estimated_coverage':selected['coverage'], 'search_seconds':search_seconds,
                    'api_seconds':cache['api_elapsed_seconds'] if cache else 0,
                    'seed_generation_excluded_from_baseline':True,
                    'preparation_seconds':cache['preparation_seconds'] if cache else 0,
                    'validation_seconds':cache['validation_seconds'] if cache else 0,
                    'repair_count':cache['repaired_suite_count'] if cache else 0,
                    'one_off_seconds':search_seconds+(cache['api_elapsed_seconds']+cache['preparation_seconds']+cache['validation_seconds'] if cache else 0),
                    'amortized_10_seconds':search_seconds+((cache['api_elapsed_seconds']+cache['preparation_seconds']+cache['validation_seconds'])/10 if cache else 0)})
            print(f'Completed {pair_id} seed {seed}', flush=True)
        future = uniformly_exclude_misrecorded(load_instance(DATA,*target,.05))
        if train.configuration_ids != future.configuration_ids:
            raise ValueError('Target configuration identity changed; cannot evaluate locked suites')
        truth = Fitness(future)
        lookup={x:i for i,x in enumerate(future.configuration_ids)}
        for row in locked:
            bits=np.zeros(future.n,dtype=np.uint8)
            for config in row['selected_ids']:
                bits[lookup[config]]=1
            measured=truth(bits)
            row.update(actual_recall=measured['recall'] if truth.regression_count else None,
                actual_cost=measured['cost'], actual_cost_fraction=measured['cost']/float(future.new_runtime.sum()),
                actual_coverage=measured['coverage'], heldout_regressions=truth.regression_count,
                suite_size=len(row['selected_ids']))
            rows.append(row)
        print(f'Completed {pair_id}, heldout regressions {truth.regression_count}',flush=True)
    results_path.write_text(json.dumps(rows, separators=(',', ':'),allow_nan=False),encoding='utf8')
    fields=['instance','method','pool','seed','actual_recall','actual_cost_fraction','actual_coverage',
            'suite_size','search_seconds','api_seconds','one_off_seconds','amortized_10_seconds','heldout_regressions']
    with (ROOT/'run_metrics.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); w.writeheader();w.writerows(rows)
    comparisons=[]
    for pair in map(lambda p:'__'.join(p),TARGETS):
        base=[r for r in rows if r['instance']==pair and r['method']=='nsga2']
        for label in map(str,POOLS):
            selected=[r for r in rows if r['instance']==pair and r['method']=='llm' and r['pool']==label]
            for other in ('nsga2','matched_random','matched_coverage'):
                compar=base if other=='nsga2' else [r for r in rows if r['instance']==pair and r['method']==other and r['pool']==label]
                a=[r['actual_recall'] for r in selected if r['actual_recall'] is not None]
                b=[r['actual_recall'] for r in compar if r['actual_recall'] is not None]
                if not a or not b: continue
                comparisons.append({'instance':pair,'pool':label,'other':other,
                    'llm_median_recall':median(a),'other_median_recall':median(b),
                    'llm_median_actual_cost_fraction':median(r['actual_cost_fraction'] for r in selected),
                    'other_median_actual_cost_fraction':median(r['actual_cost_fraction'] for r in compar),
                    'a12_llm_greater':a12(a,b),'p_unadjusted':(1.0 if len(set(a+b)) == 1 else float(mannwhitneyu(a,b,alternative='two-sided').pvalue)),
                    'llm_median_search_seconds':median(r['search_seconds'] for r in selected),
                    'other_median_search_seconds':median(r['search_seconds'] for r in compar),
                    'llm_api_seconds':selected[0]['api_seconds']})
    if any(not np.isfinite(row['p_unadjusted']) for row in comparisons):
        raise ValueError('Statistical comparisons contain non-finite p-values')
    ranked = sorted(range(len(comparisons)), key=lambda i: comparisons[i]['p_unadjusted'])
    cumulative = 0.0
    for rank, index in enumerate(ranked):
        cumulative = max(cumulative, min(1.0, comparisons[index]['p_unadjusted'] * (len(ranked)-rank)))
        comparisons[index]['p_holm_27'] = cumulative
    with (ROOT/'comparisons.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(comparisons[0]));w.writeheader();w.writerows(comparisons)
    print(f'Saved {len(rows)} runs and {len(comparisons)} comparisons',flush=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', default=str(ROOT))
    parser.add_argument('--seed-cache', help='Directory containing recorded seed JSON files')
    args = parser.parse_args()
    ROOT = Path(args.output)
    SEED_ROOT = Path(args.seed_cache) if args.seed_cache else None
    main()

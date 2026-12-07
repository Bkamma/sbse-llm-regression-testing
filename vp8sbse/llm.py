"""Generate auditable LLM seed suites without exposing measurements."""
import json
import os
from pathlib import Path

import numpy as np
from dotenv import load_dotenv


def generate_seeds(instance, output_path, model, random_seed=42, candidate_count=128):
    from openai import OpenAI
    load_dotenv()
    if not os.environ.get('OPENAI_API_KEY'):
        raise RuntimeError('OPENAI_API_KEY is missing. Add it to .env or your environment.')
    rng = np.random.default_rng(random_seed)
    indices = sorted(rng.choice(instance.n, min(candidate_count, instance.n), replace=False).tolist())
    candidates = [{'index': i, 'features': {name: int(value) for name, value in zip(instance.feature_names, instance.features[i])}}
                  for i in indices]
    prompt = ('Select eight diverse test suites for VP8 configuration regression testing. '
              'Use only candidate indices supplied below. Return JSON as {"suites": [[index, ...], ...]}. '
              'Each suite must contain 4 to 20 distinct indices. Cover varied option combinations. '
              'Do not infer future performance measurements. Release pair: '
              + ' to '.join(instance.pair) + '\nCandidates:\n' + json.dumps(candidates))
    response = OpenAI().responses.create(model=model, input=prompt,
        text={'format': {'type': 'json_schema', 'name': 'seed_suites', 'strict': True,
                         'schema': {'type': 'object', 'properties': {'suites': {'type': 'array', 'items': {'type': 'array', 'items': {'type': 'integer'}}}}, 'required': ['suites'], 'additionalProperties': False}}})
    raw = response.output_text
    parsed = json.loads(raw)
    allowed = set(indices)
    accepted, rejected, seen = [], [], set()
    for suite in parsed.get('suites', []):
        if not isinstance(suite, list) or not 4 <= len(suite) <= 20 or any(type(i) is not int or i not in allowed for i in suite) or len(set(suite)) != len(suite):
            rejected.append(suite)
            continue
        key = tuple(sorted(suite))
        if key in seen:
            rejected.append(suite)
            continue
        seen.add(key)
        accepted.append([instance.configuration_ids[i] for i in key])
    record = {'model': model, 'response_model': response.model, 'pair': list(instance.pair), 'random_seed': random_seed,
              'prompt': prompt, 'response': raw, 'accepted_suites': accepted, 'rejected_suites': rejected}
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_text(json.dumps(record, indent=2), encoding='utf-8')
    if not accepted:
        raise ValueError(f'No valid suites returned; response saved to {output_path}')
    return record


def load_seeds(instance, path):
    record = json.loads(Path(path).read_text(encoding='utf-8'))
    if record['pair'] != list(instance.pair):
        raise ValueError('Seed file release pair does not match the instance')
    lookup = {config: i for i, config in enumerate(instance.configuration_ids)}
    suites = []
    for ids in record['accepted_suites']:
        if not ids or any(config not in lookup for config in ids):
            raise ValueError('Seed file contains an ineligible or empty suite')
        bits = np.zeros(instance.n, dtype=np.uint8)
        for config in ids:
            bits[lookup[config]] = 1
        suites.append(bits)
    if not suites:
        raise ValueError('Seed file has no valid suites')
    return suites

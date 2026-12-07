"""One user-chosen preference demonstration, scored on a held-out transition."""
import json
from pathlib import Path
import numpy as np
from vp8sbse.data import load_instance
from vp8sbse.fitness import Fitness
from vp8sbse.search import run_search
from experiments.prospective import DATA, THRESHOLD, BUDGET, uniformly_exclude_misrecorded, historical_seeds

train = uniformly_exclude_misrecorded(load_instance(DATA, 'v1.2.0', 'v1.3.0', THRESHOLD))
objective = Fitness(train)
cap = .1 * float(train.new_runtime.sum())
preference = {'max_cost': cap, 'recall_weight': 0.0, 'coverage_weight': 1.0}
recorded_front = []
def review(front):
    recorded_front.extend(front)
    return preference
seed_suites = historical_seeds(train)
result = run_search('interactive', objective, train.n, BUDGET, 201, population_size=40,
                    mutation_rate=.0004, seed_suites=seed_suites, review=review)
# The user's declared tradeoff was supplied before the reviewed front was shown;
# pick only from prior predicted coverage/cost, never from held-out outcomes.
viable = [p for p in result['front'] if p['cost'] <= cap]
chosen = max(viable, key=lambda p: (p['coverage'], -p['cost'])) if viable else min(result['front'], key=lambda p: p['cost'])
selected_ids = [train.configuration_ids[i] for i in chosen['suite']]
baseline = run_search('seeded', objective, train.n, BUDGET, 201, population_size=40, mutation_rate=.0004, seed_suites=seed_suites)
baseline_viable = [p for p in baseline['front'] if p['cost'] <= cap]
baseline_choice = max(baseline_viable, key=lambda p: (p['coverage'], -p['cost'])) if baseline_viable else min(baseline['front'], key=lambda p: p['cost'])
future = uniformly_exclude_misrecorded(load_instance(DATA, 'v1.3.0', 'v1.4.0', THRESHOLD))
assert train.configuration_ids == future.configuration_ids
selected = np.zeros(future.n, dtype=np.uint8)
lookup = {key: index for index, key in enumerate(future.configuration_ids)}
for key in selected_ids:
    selected[lookup[key]] = 1
truth = Fitness(future)
actual = truth(selected)
baseline_mask = np.zeros(future.n, dtype=np.uint8)
baseline_mask[baseline_choice['suite']] = 1
baseline_actual = truth(baseline_mask)
record = {'participant_input': 'Balance coverage and test cost',
          'provenance': 'User selected this preference in project conversation before the front was displayed; no practitioner observed or reviewed that front.',
          'operationalization': 'Coverage weight 1, historical regression recall weight 0, estimated runtime cap 10% of prior release full-suite cost. These numeric choices were set by implementation.',
          'training_pair': list(train.pair), 'heldout_pair': list(future.pair),
          'seed': 201, 'budget': BUDGET, 'review': result['review'],
          'chosen_from_predicted_front': chosen, 'selected_ids': selected_ids,
          'heldout_recall': actual['recall'] if truth.regression_count else None,
          'heldout_coverage': actual['coverage'], 'heldout_cost': actual['cost'],
          'heldout_cost_fraction': actual['cost']/float(future.new_runtime.sum()),
          'heldout_regressions': truth.regression_count,
          'caveat': 'Single user preference setting; front not observed by participant; not a human-subject study.',
          'matched_unreviewed': {'chosen_from_predicted_front': baseline_choice,
                                 'heldout_recall': baseline_actual['recall'] if truth.regression_count else None,
                                 'heldout_coverage': baseline_actual['coverage'],
                                 'heldout_cost': baseline_actual['cost'],
                                 'heldout_cost_fraction': baseline_actual['cost'] / float(future.new_runtime.sum()),
                                 'suite_size': int(baseline_mask.sum())}}
out = Path('results/prospective/human_preference_demo.json')
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(record, indent=2, allow_nan=False), encoding='utf8')
print('Selected', len(selected_ids), 'configs; held-out recall', record['heldout_recall'], 'coverage', record['heldout_coverage'], 'actual cost fraction', record['heldout_cost_fraction'])

"""Budget-controlled multi-objective searches over binary VP8 test suites."""
from __future__ import annotations

import math
import random
import time


def _objectives(candidate):
    detection = candidate.get("detection_score")
    # When a transition has no qualifying regression, detection is undefined.
    # Use a common neutral value so coverage and cost still define the front.
    return (0.0 if detection is None else float(detection),
            float(candidate["coverage"]), -float(candidate["cost"]))


def _dominates(a, b):
    x, y = _objectives(a), _objectives(b)
    return all(i >= j for i, j in zip(x, y)) and any(i > j for i, j in zip(x, y))


def _fronts(population):
    """Fast non-dominated sorting, preserving duplicate individuals."""
    dominated = [[] for _ in population]
    counts = [0] * len(population)
    for i in range(len(population)):
        for j in range(i + 1, len(population)):
            if _dominates(population[i], population[j]):
                dominated[i].append(j)
                counts[j] += 1
            elif _dominates(population[j], population[i]):
                dominated[j].append(i)
                counts[i] += 1
    current = [i for i, count in enumerate(counts) if count == 0]
    result = []
    while current:
        result.append(current)
        following = []
        for i in current:
            for j in dominated[i]:
                counts[j] -= 1
                if counts[j] == 0:
                    following.append(j)
        current = following
    return result


def _crowding(population, indices):
    distances = {i: 0.0 for i in indices}
    if len(indices) <= 2:
        return {i: math.inf for i in indices}
    for k in range(len(_objectives(population[indices[0]]))):
        ordered = sorted(indices, key=lambda i: _objectives(population[i])[k])
        low = _objectives(population[ordered[0]])[k]
        high = _objectives(population[ordered[-1]])[k]
        if high == low:
            continue
        distances[ordered[0]] = distances[ordered[-1]] = math.inf
        for j in range(1, len(ordered) - 1):
            distances[ordered[j]] += (_objectives(population[ordered[j + 1]])[k] -
                                      _objectives(population[ordered[j - 1]])[k]) / (high - low)
    return distances


def _preference_score(candidate, preference):
    """Within a Pareto rank, favor the cost limit and stated trade-off."""
    target = float(preference["max_cost"])
    recall_weight = float(preference.get("recall_weight", 1.0))
    severity_weight = float(preference.get("severity_weight", 0.0))
    coverage_weight = float(preference.get("coverage_weight", 1.0))
    cost_weight = float(preference.get("cost_weight", 0.0))
    recall = candidate["recall"] if candidate["recall"] is not None else 0.0
    severity_recall = candidate.get("severity_recall")
    severity_recall = 0.0 if severity_recall is None else float(severity_recall)
    cost_fraction = float(candidate["cost"]) / target
    quality = (recall_weight * float(recall)
               + severity_weight * severity_recall
               + coverage_weight * float(candidate["coverage"])
               + cost_weight * max(0.0, 1.0 - cost_fraction))
    within = cost_fraction <= 1.0
    excess = max(0.0, cost_fraction - 1.0)
    return (within, quality - excess)


def _ordered(population, preference=None):
    order = []
    for indices in _fronts(population):
        crowding = _crowding(population, indices)
        if preference:
            indices.sort(key=lambda i: (*_preference_score(population[i], preference), crowding[i]), reverse=True)
        else:
            indices.sort(key=lambda i: crowding[i], reverse=True)
        order.extend(indices)
    return order


def _random_suite(n, rng):
    # Log-uniform cardinalities cover small and large suites without assuming a density.
    size = min(n, max(1, round(math.exp(rng.uniform(0, math.log(n))))))
    suite = [0] * n
    for i in rng.sample(range(n), size):
        suite[i] = 1
    return suite


def _valid_suite(suite, n):
    if len(suite) != n or any(x not in (0, 1, False, True) for x in suite) or not any(suite):
        raise ValueError("Each seed suite must be a nonempty binary vector of n_bits length")
    return [int(x) for x in suite]


def run_search(method, evaluator, n_bits, budget, seed, population_size=40,
               mutation_rate=None, seed_suites=None, preference=None, review=None,
               progress=None, initial_population=None, on_evaluation=None):
    """Run search with one evaluation charged per call to evaluator.

    Methods: random, nsga2, seeded, interactive, greedy, sampled_greedy. The evaluator receives
    a binary list and returns detection_score, recall, severity_recall, coverage, cost and optionally severity.
    Seed suites are binary vectors. Preference is a dict with positive max_cost
    and optional recall, severity, coverage and cost weights. review(front) may return it.
    History snapshots and the final front store selected indices in 'suite'.
    """
    methods = {"random", "nsga2", "seeded", "interactive", "greedy", "sampled_greedy"}
    if method not in methods:
        raise ValueError(f"Unknown method {method!r}; choose from {sorted(methods)}")
    if n_bits < 1 or budget < 1 or population_size < 2:
        raise ValueError("n_bits and budget must be positive; population_size must be at least 2")
    if mutation_rate is None:
        mutation_rate = 1 / n_bits
    if not 0 <= mutation_rate <= 1:
        raise ValueError("mutation_rate must be between 0 and 1")
    if method in {"seeded", "interactive"} and not seed_suites and not initial_population:
        raise ValueError("Seeded methods require at least one validated seed suite")
    if initial_population is not None and seed_suites:
        raise ValueError("Provide seed_suites or initial_population, not both")
    if method == "interactive" and preference is None and review is None:
        raise ValueError("Interactive search requires a preference profile or review callback")
    if preference is not None and float(preference.get("max_cost", 0)) <= 0:
        raise ValueError("Preference max_cost must be positive")
    seeds = [_valid_suite(s, n_bits) for s in (seed_suites or [])]
    initial = [_valid_suite(s, n_bits) for s in (initial_population or [])]
    if initial and (len(initial) < 2 or len(initial) > population_size or len(initial) > budget):
        raise ValueError("initial_population must contain 2..population_size suites and fit within budget")
    rng = random.Random(seed)
    start = time.perf_counter()
    archive = []
    history = []
    evaluations = 0
    active_preference = None
    review_record = None
    interval = max(1, population_size)
    midpoint = max(1, budget // 2)

    def snapshot(force=False):
        if not force and evaluations % interval:
            return
        record = {"evaluations": evaluations, "front": [dict(c) for c in archive]}
        if not history or history[-1]["evaluations"] != evaluations:
            history.append(record)
            if progress:
                progress(record)

    def evaluate(bits):
        nonlocal evaluations, archive
        values = dict(evaluator(bits))
        for key in ("recall", "coverage", "cost"):
            if key not in values:
                raise ValueError(f"Evaluator did not return {key}")
        recall = values["recall"]
        if recall is not None and math.isnan(float(recall)):
            recall = None
        severity_recall = values.get("severity_recall")
        if severity_recall is not None and math.isnan(float(severity_recall)):
            severity_recall = None
        detection_score = values.get("detection_score")
        if detection_score is not None and math.isnan(float(detection_score)):
            detection_score = None
        candidate = {"recall": None if recall is None else float(recall),
                     "severity_recall": None if severity_recall is None else float(severity_recall),
                     "detection_score": None if detection_score is None else float(detection_score),
                     "coverage": float(values["coverage"]), "cost": float(values["cost"]),
                     "severity": float(values.get("severity", 0.0)),
                     "suite": [i for i, bit in enumerate(bits) if bit]}
        if not all(math.isfinite(float(v)) for v in (candidate["coverage"], candidate["cost"])):
            raise ValueError("Evaluator returned non-finite coverage or cost")
        if candidate["recall"] is not None and not math.isfinite(candidate["recall"]):
            raise ValueError("Evaluator returned non-finite recall")
        if candidate["severity_recall"] is not None and not math.isfinite(candidate["severity_recall"]):
            raise ValueError("Evaluator returned non-finite severity recall")
        if candidate["detection_score"] is not None and not math.isfinite(candidate["detection_score"]):
            raise ValueError("Evaluator returned non-finite detection score")
        evaluations += 1
        if not any(_dominates(old, candidate) or _objectives(old) == _objectives(candidate) for old in archive):
            archive = [old for old in archive if not _dominates(candidate, old)]
            archive.append(candidate)
        if on_evaluation:
            on_evaluation(dict(candidate), evaluations)
        snapshot()
        return candidate

    if method == "random":
        while evaluations < budget:
            evaluate(_random_suite(n_bits, rng))
    elif method in {"greedy", "sampled_greedy"}:
        # Each candidate addition is one charged evaluation, including rejected moves.
        selected = [0] * n_bits
        remaining = list(range(n_bits))
        while remaining and evaluations < budget:
            best, best_index = None, None
            candidates = (rng.sample(remaining, min(16, len(remaining)))
                          if method == "sampled_greedy" else remaining)
            for index in candidates:
                if evaluations >= budget:
                    break
                trial = selected.copy()
                trial[index] = 1
                candidate = evaluate(trial)
                key = (candidate["coverage"], -candidate["cost"], -index)
                if best is None or key > best:
                    best, best_index = key, index
            if best_index is not None:
                selected[best_index] = 1
                remaining.remove(best_index)
        # Once the full suite is reached, repeat it to use the requested budget.
        while evaluations < budget:
            evaluate(selected)
    else:
        size = min(population_size, budget)
        if method in {"seeded", "interactive"}:
            size = min(size, midpoint)
        population = []
        for i in range(size):
            if initial and i < len(initial):
                bits = initial[i]
            elif method in {"seeded", "interactive"} and i < len(seeds):
                bits = seeds[i]
            else:
                bits = _random_suite(n_bits, rng)
            population.append(evaluate(bits))
        if method in {"seeded", "interactive"} and evaluations == midpoint:
            snapshot(force=True)
        while evaluations < budget:
            if method == "interactive" and active_preference is None and evaluations >= midpoint:
                snapshot(force=True)
                offered = [dict(c) for c in archive]
                active_preference = review(offered) if review else dict(preference)
                if not active_preference or float(active_preference.get("max_cost", 0)) <= 0:
                    raise ValueError("Review must return a preference with positive max_cost")
                review_record = {"evaluations": evaluations, "front": offered,
                                 "preference": dict(active_preference)}
            # Stop the current batch exactly at the interaction point.
            limit = min(size, budget - evaluations)
            if method in {"seeded", "interactive"} and evaluations < midpoint:
                limit = min(limit, midpoint - evaluations)
            ranking = _ordered(population, active_preference)
            rank_by_index = {idx: rank for rank, idx in enumerate(ranking)}
            offspring = []
            for _ in range(limit):
                def tournament():
                    a, b = rng.randrange(len(population)), rng.randrange(len(population))
                    return population[a if rank_by_index[a] < rank_by_index[b] else b]
                first, second = tournament(), tournament()
                left, right = set(first["suite"]), set(second["suite"])
                child = [int((i in left) if rng.random() < 0.5 else (i in right)) for i in range(n_bits)]
                for i in range(n_bits):
                    if rng.random() < mutation_rate:
                        child[i] = 1 - child[i]
                if not any(child):
                    child[rng.randrange(n_bits)] = 1
                offspring.append(evaluate(child))
            if method in {"seeded", "interactive"} and evaluations == midpoint:
                snapshot(force=True)
            combined = population + offspring
            population = [combined[i] for i in _ordered(combined, active_preference)[:size]]
    snapshot(force=True)
    return {"method": method, "seed": seed, "elapsed_seconds": time.perf_counter() - start,
            "evaluations": evaluations, "front": archive, "history": history,
            "preference": active_preference, "review": review_record}

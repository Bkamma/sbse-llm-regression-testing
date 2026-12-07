"""Objective evaluation for measured configuration-test suites."""
from __future__ import annotations

import numpy as np


class Fitness:
    """Evaluate binary suite masks; costs retain the dataset's original units.

    Coverage uses pairs of distinct feature columns and their observed binary
    values. Severity is the sum of relative runtime increases for detected
    regressions. Recall is NaN when the instance has no qualifying regressions.
    """

    def __init__(self, instance):
        self.instance = instance
        self.relative_change = instance.new_runtime / instance.old_runtime - 1.0
        self.regressions = self.relative_change > instance.regression_threshold
        self.regression_count = int(self.regressions.sum())
        columns = []
        features = instance.features
        for first in range(features.shape[1]):
            for second in range(first + 1, features.shape[1]):
                codes = features[:, first] * 2 + features[:, second]
                for value in np.unique(codes):
                    columns.append(codes == value)
        self.pair_count = len(columns)
        matrix = np.stack(columns, axis=1) if columns else np.empty((instance.n, 0), dtype=bool)
        self.packed_pairs = np.packbits(matrix, axis=1)

    def __call__(self, suite):
        mask = np.asarray(suite)
        if mask.ndim != 1 or len(mask) != self.instance.n or not np.all((mask == 0) | (mask == 1)):
            raise ValueError('Suite must be a binary vector matching the instance')
        selected = mask.astype(bool)
        if not selected.any():
            raise ValueError('Empty suites are not allowed')
        detected = selected & self.regressions
        recall = float(detected.sum() / self.regression_count) if self.regression_count else float('nan')
        if self.pair_count:
            union = np.bitwise_or.reduce(self.packed_pairs[selected], axis=0)
            coverage = float(np.unpackbits(union).sum() / self.pair_count)
        else:
            coverage = 1.0
        return {'recall': recall, 'coverage': coverage,
                'cost': float(self.instance.new_runtime[selected].sum()),
                'severity': float(self.relative_change[detected].sum())}

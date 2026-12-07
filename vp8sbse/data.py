"""Load and audit the measured VP8 configuration dataset."""
from __future__ import annotations

import csv
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

MEASUREMENTS = "measurements.csv"
METRICS = ("revision", "performance", "size", "energy", "cpu")
INVALID_FROM = (1, 4, 0)


def revision_key(revision: str):
    match = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)(?:-p(\d+))?", revision)
    if not match:
        raise ValueError(f"Unrecognized revision: {revision}")
    return tuple(int(value or 0) for value in match.groups())


@dataclass
class Instance:
    pair: tuple[str, str]
    feature_names: tuple[str, ...]
    features: np.ndarray
    configuration_ids: tuple[str, ...]
    old_runtime: np.ndarray
    new_runtime: np.ndarray
    regression_threshold: float

    @property
    def n(self):
        return len(self.configuration_ids)


def read_measurements(data_dir):
    path = Path(data_dir) / MEASUREMENTS
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream, delimiter=";")
        if not reader.fieldnames or any(name not in reader.fieldnames for name in METRICS):
            raise ValueError(f"Missing required columns in {path}")
        feature_names = tuple(name for name in reader.fieldnames if name not in METRICS)
        rows = list(reader)
    if not rows:
        raise ValueError(f"No measurements in {path}")
    return feature_names, rows


def audit_dataset(data_dir):
    feature_names, rows = read_measurements(data_dir)
    configs, keys, revisions = set(), set(), {}
    duplicates, missing, invalid = 0, 0, {}
    for row in rows:
        if any(value is None or value == "" for value in row.values()):
            missing += 1
            continue
        config = tuple(row[name] for name in feature_names)
        key = (row['revision'], config)
        duplicates += key in keys
        keys.add(key)
        configs.add(config)
        rev = row['revision']
        revisions[rev] = revisions.get(rev, 0) + 1
        if revision_key(rev)[:3] >= INVALID_FROM and row['rtQuality'] == '1' and row['twoPass'] == '1':
            invalid[rev] = invalid.get(rev, 0) + 1
    path = Path(data_dir) / MEASUREMENTS
    return {'source': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'rows': len(rows), 'unique_configurations': len(configs), 'revisions': dict(sorted(revisions.items(), key=lambda x: revision_key(x[0]))),
            'feature_names': list(feature_names), 'duplicate_revision_configurations': duplicates,
            'rows_with_missing_values': missing, 'excluded_misrecorded_rows_by_revision': invalid,
            'runtime_unit': 'source units (VP8 dataset README does not specify unit)',
            'exclusion_rule': 'Exclude rtQuality=1 and twoPass=1 in revisions v1.4.0 and later; intersect eligible configurations across both releases.'}


def available_pairs(data_dir):
    _, rows = read_measurements(data_dir)
    revisions = sorted({row['revision'] for row in rows}, key=revision_key)
    return list(zip(revisions, revisions[1:]))


def load_instance(data_dir, old_revision, new_revision, regression_threshold=0.05):
    if regression_threshold < 0:
        raise ValueError('Regression threshold must be non-negative')
    feature_names, rows = read_measurements(data_dir)
    pairs = available_pairs(data_dir)
    if (old_revision, new_revision) not in pairs:
        raise ValueError('Revisions must be an adjacent pair in the dataset')
    by_revision = {old_revision: {}, new_revision: {}}
    for row in rows:
        revision = row['revision']
        if revision not in by_revision:
            continue
        if revision_key(revision)[:3] >= INVALID_FROM and row['rtQuality'] == '1' and row['twoPass'] == '1':
            continue
        try:
            config = tuple(int(row[name]) for name in feature_names)
            runtime = float(row['performance'])
        except (TypeError, ValueError) as exc:
            raise ValueError(f'Invalid measurement in {revision}') from exc
        if any(value not in (0, 1) for value in config) or not np.isfinite(runtime) or runtime <= 0:
            raise ValueError(f'Invalid feature value or runtime in {revision}')
        if config in by_revision[revision]:
            raise ValueError(f'Duplicate configuration in {revision}')
        by_revision[revision][config] = runtime
    configs = sorted(by_revision[old_revision].keys() & by_revision[new_revision].keys())
    if not configs:
        raise ValueError('No eligible configurations shared by the selected revisions')
    ids = tuple(''.join(map(str, config)) for config in configs)
    return Instance((old_revision, new_revision), feature_names, np.asarray(configs, dtype=np.uint8), ids,
                    np.asarray([by_revision[old_revision][c] for c in configs], dtype=float),
                    np.asarray([by_revision[new_revision][c] for c in configs], dtype=float), float(regression_threshold))

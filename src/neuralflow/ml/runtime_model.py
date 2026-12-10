"""Small serializable random-forest regressor trained on measured job runtimes."""

from __future__ import annotations

import json
import math
import os
import random
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from neuralflow.jobs.types import JobType
from neuralflow.ml.work_features import work_features

MODEL_FORMAT_VERSION = 1
MIN_SAMPLES_PER_TYPE = 5
TREE_COUNT = 31
MAX_TREE_DEPTH = 4


@dataclass(frozen=True)
class RuntimeMeasurement:
    """One observed duration from an actual built-in job execution."""

    job_type: JobType
    params: dict[str, Any]
    duration_ms: float


@dataclass(frozen=True)
class _TypeForest:
    feature_count: int
    trees: tuple[dict[str, Any], ...]
    minimum_runtime_ms: float
    maximum_runtime_ms: float
    samples: int


class RuntimeModel:
    """Predict bounded job runtimes from per-type random-forest regressors."""

    def __init__(self, forests: dict[JobType, _TypeForest], trained_at_utc: str):
        self.forests = forests
        self.trained_at_utc = trained_at_utc

    @classmethod
    def fit(cls, measurements: list[RuntimeMeasurement], seed: int = 1729) -> RuntimeModel:
        """Fit one bagged random forest per job type using measured durations."""

        grouped: dict[JobType, list[tuple[tuple[float, ...], float]]] = defaultdict(list)
        for measurement in measurements:
            if not math.isfinite(measurement.duration_ms) or measurement.duration_ms <= 0:
                continue
            features = work_features(measurement.job_type, measurement.params)
            grouped[measurement.job_type].append((features, math.log(measurement.duration_ms)))

        forests: dict[JobType, _TypeForest] = {}
        for job_type, samples in grouped.items():
            distinct = {features for features, _target in samples}
            if len(samples) < MIN_SAMPLES_PER_TYPE or len(distinct) < 3:
                continue
            feature_count = len(samples[0][0])
            if any(len(features) != feature_count for features, _ in samples):
                continue
            trees = tuple(
                _fit_tree(samples, random.Random(seed + tree_index))
                for tree_index in range(TREE_COUNT)
            )
            durations = [math.exp(target) for _features, target in samples]
            forests[job_type] = _TypeForest(
                feature_count=feature_count,
                trees=trees,
                minimum_runtime_ms=min(durations),
                maximum_runtime_ms=max(durations),
                samples=len(samples),
            )

        if not forests:
            raise ValueError(
                f"need at least {MIN_SAMPLES_PER_TYPE} measured samples at three distinct "
                "input sizes for at least one job type"
            )
        return cls(forests, datetime.now(UTC).isoformat())

    def predict(self, job_type: JobType, params: dict[str, Any]) -> float | None:
        """Return a positive runtime estimate in milliseconds, or None if unsupported."""

        forest = self.forests.get(job_type)
        if forest is None:
            return None
        features = work_features(job_type, params)
        if len(features) != forest.feature_count:
            return None
        log_prediction = sum(_predict_tree(tree, features) for tree in forest.trees) / len(
            forest.trees
        )
        prediction = math.exp(log_prediction)
        return min(max(prediction, forest.minimum_runtime_ms), forest.maximum_runtime_ms)

    def sample_counts(self) -> dict[str, int]:
        """Return the number of measured samples used for each fitted job type."""

        return {job_type.value: forest.samples for job_type, forest in self.forests.items()}

    def to_dict(self) -> dict[str, Any]:
        """Serialize the model as versioned JSON data, without executable objects."""

        return {
            "format_version": MODEL_FORMAT_VERSION,
            "algorithm": "bootstrap-random-forest-regressor",
            "trained_at_utc": self.trained_at_utc,
            "forests": {
                job_type.value: {
                    "feature_count": forest.feature_count,
                    "trees": list(forest.trees),
                    "minimum_runtime_ms": forest.minimum_runtime_ms,
                    "maximum_runtime_ms": forest.maximum_runtime_ms,
                    "samples": forest.samples,
                }
                for job_type, forest in self.forests.items()
            },
        }

    def save(self, path: str | Path) -> None:
        """Atomically write the model file; generated model files are not source code."""

        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n"
        temporary_name = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=target.parent, delete=False
            ) as temporary_file:
                temporary_name = temporary_file.name
                temporary_file.write(payload)
                temporary_file.flush()
                os.fsync(temporary_file.fileno())
            os.replace(temporary_name, target)
        finally:
            if temporary_name and os.path.exists(temporary_name):
                os.unlink(temporary_name)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> RuntimeModel:
        """Parse and structurally validate a versioned model document."""

        if payload.get("format_version") != MODEL_FORMAT_VERSION:
            raise ValueError("unsupported runtime model format version")
        if payload.get("algorithm") != "bootstrap-random-forest-regressor":
            raise ValueError("unsupported runtime model algorithm")
        forests: dict[JobType, _TypeForest] = {}
        raw_forests = payload.get("forests")
        if not isinstance(raw_forests, dict):
            raise ValueError("runtime model forests must be an object")
        for raw_job_type, raw_forest in raw_forests.items():
            job_type = JobType(raw_job_type)
            feature_count = int(raw_forest["feature_count"])
            trees = tuple(raw_forest["trees"])
            if not trees or feature_count < 1:
                raise ValueError("runtime model forest is empty")
            for tree in trees:
                _validate_tree(tree, feature_count)
            minimum = float(raw_forest["minimum_runtime_ms"])
            maximum = float(raw_forest["maximum_runtime_ms"])
            samples = int(raw_forest["samples"])
            if not (0 < minimum <= maximum) or samples < MIN_SAMPLES_PER_TYPE:
                raise ValueError("runtime model measurement metadata is invalid")
            forests[job_type] = _TypeForest(
                feature_count=feature_count,
                trees=trees,
                minimum_runtime_ms=minimum,
                maximum_runtime_ms=maximum,
                samples=samples,
            )
        if not forests:
            raise ValueError("runtime model has no trained job types")
        trained_at = payload.get("trained_at_utc")
        if not isinstance(trained_at, str):
            raise ValueError("runtime model training timestamp is missing")
        return cls(forests, trained_at)

    @classmethod
    def load(cls, path: str | Path) -> RuntimeModel | None:
        """Load a model safely; absent or invalid files mean no model is available."""

        try:
            payload = json.loads(Path(path).read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                return None
            return cls.from_dict(payload)
        except (OSError, TypeError, ValueError, KeyError, json.JSONDecodeError):
            return None


def _fit_tree(samples: list[tuple[tuple[float, ...], float]], rng: random.Random) -> dict[str, Any]:
    bootstrap = [samples[rng.randrange(len(samples))] for _ in samples]
    return _build_node(bootstrap, rng, depth=0)


def _build_node(
    samples: list[tuple[tuple[float, ...], float]], rng: random.Random, depth: int
) -> dict[str, Any]:
    targets = [target for _features, target in samples]
    leaf = {"value": sum(targets) / len(targets)}
    if depth >= MAX_TREE_DEPTH or len(samples) < 4 or len(set(targets)) < 2:
        return leaf

    feature_count = len(samples[0][0])
    feature_subset_size = max(1, math.ceil(math.sqrt(feature_count)))
    features = rng.sample(range(feature_count), feature_subset_size)
    parent_error = _sum_squared_error(targets)
    best_split = None
    best_error = parent_error

    for feature_index in features:
        values = sorted({feature_values[feature_index] for feature_values, _ in samples})
        thresholds = [(left + right) / 2 for left, right in zip(values, values[1:], strict=False)]
        if len(thresholds) > 12:
            thresholds = rng.sample(thresholds, 12)
        for threshold in thresholds:
            left = [sample for sample in samples if sample[0][feature_index] <= threshold]
            right = [sample for sample in samples if sample[0][feature_index] > threshold]
            if len(left) < 2 or len(right) < 2:
                continue
            error = _sum_squared_error([target for _features, target in left])
            error += _sum_squared_error([target for _features, target in right])
            if error < best_error:
                best_split = (feature_index, threshold, left, right)
                best_error = error

    if best_split is None:
        return leaf
    feature_index, threshold, left, right = best_split
    return {
        "feature": feature_index,
        "threshold": threshold,
        "left": _build_node(left, rng, depth + 1),
        "right": _build_node(right, rng, depth + 1),
    }


def _sum_squared_error(values: list[float]) -> float:
    mean = sum(values) / len(values)
    return sum((value - mean) ** 2 for value in values)


def _predict_tree(tree: dict[str, Any], features: tuple[float, ...]) -> float:
    if "value" in tree:
        return float(tree["value"])
    feature_index = int(tree["feature"])
    child = "left" if features[feature_index] <= float(tree["threshold"]) else "right"
    return _predict_tree(tree[child], features)


def _validate_tree(tree: Any, feature_count: int) -> None:
    if not isinstance(tree, dict):
        raise ValueError("runtime model tree node must be an object")
    if "value" in tree:
        if not math.isfinite(float(tree["value"])):
            raise ValueError("runtime model leaf is not finite")
        return
    feature_index = int(tree["feature"])
    threshold = float(tree["threshold"])
    if not 0 <= feature_index < feature_count or not math.isfinite(threshold):
        raise ValueError("runtime model split is invalid")
    _validate_tree(tree["left"], feature_count)
    _validate_tree(tree["right"], feature_count)

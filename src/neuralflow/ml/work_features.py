"""Bounded numeric features for the supported deterministic MVP job handlers."""

from __future__ import annotations

import math
from typing import Any

from neuralflow.jobs.types import JobType


def work_features(job_type: JobType, params: dict[str, Any]) -> tuple[float, ...]:
    """Return log-scaled size/shape features, matching real job input dimensions."""

    if job_type is JobType.MATRIX_MULTIPLICATION:
        rows = len(params["matrix_a"])
        inner = len(params["matrix_a"][0])
        columns = len(params["matrix_b"][0])
        operations = rows * inner * columns
        return tuple(math.log(max(1, value)) for value in (rows, inner, columns, operations))
    if job_type is JobType.PRIME_SIEVE:
        limit = int(params["limit"])
        operation_proxy = limit * max(1.0, math.log(max(2.0, math.log(limit))))
        return math.log(limit), math.log(operation_proxy)
    if job_type is JobType.SORTING:
        count = len(params["values"])
        operation_proxy = count * math.log2(max(2, count))
        return math.log(count), math.log(operation_proxy)
    raise ValueError(f"unsupported job type: {job_type}")

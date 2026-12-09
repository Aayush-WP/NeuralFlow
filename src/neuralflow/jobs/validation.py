"""Bounded input models for the supported MVP jobs."""

from __future__ import annotations

import math
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from neuralflow.jobs.types import JobType

MAX_MATRIX_DIMENSION = 64
MAX_PRIME_LIMIT = 1_000_000
MAX_SORT_VALUES = 100_000
MIN_PRIORITY = -10
MAX_PRIORITY = 10


class MatrixMultiplicationParams(BaseModel):
    """Two bounded, rectangular matrices with compatible dimensions."""

    model_config = ConfigDict(extra="forbid")

    matrix_a: list[list[float]] = Field(
        min_length=1,
        max_length=MAX_MATRIX_DIMENSION,
    )
    matrix_b: list[list[float]] = Field(
        min_length=1,
        max_length=MAX_MATRIX_DIMENSION,
    )

    @field_validator("matrix_a", "matrix_b")
    @classmethod
    def validate_matrix_rows(cls, matrix: list[list[float]]) -> list[list[float]]:
        if not matrix or not matrix[0]:
            raise ValueError("matrices must contain at least one value")
        width = len(matrix[0])
        if width > MAX_MATRIX_DIMENSION:
            raise ValueError("matrix dimension exceeds the maximum")
        if any(len(row) != width for row in matrix):
            raise ValueError("matrices must be rectangular")
        if any(not math.isfinite(value) for row in matrix for value in row):
            raise ValueError("matrix values must be finite")
        return matrix

    @model_validator(mode="after")
    def validate_compatible_dimensions(self) -> MatrixMultiplicationParams:
        if len(self.matrix_a[0]) != len(self.matrix_b):
            raise ValueError("matrix dimensions are incompatible for multiplication")
        return self


class PrimeSieveParams(BaseModel):
    """A bounded upper limit for prime generation."""

    model_config = ConfigDict(extra="forbid")

    limit: int = Field(ge=2, le=MAX_PRIME_LIMIT)


class SortingParams(BaseModel):
    """A bounded list of finite numeric values to sort."""

    model_config = ConfigDict(extra="forbid")

    values: list[float] = Field(min_length=1, max_length=MAX_SORT_VALUES)

    @field_validator("values")
    @classmethod
    def validate_values_are_finite(cls, values: list[float]) -> list[float]:
        if any(not math.isfinite(value) for value in values):
            raise ValueError("sorting values must be finite")
        return values


class _JobSubmission(BaseModel):
    """Common fields for job submission models."""

    model_config = ConfigDict(extra="forbid")

    priority: int = Field(default=0, ge=MIN_PRIORITY, le=MAX_PRIORITY)


class MatrixMultiplicationJob(_JobSubmission):
    job_type: Literal[JobType.MATRIX_MULTIPLICATION]
    params: MatrixMultiplicationParams


class PrimeSieveJob(_JobSubmission):
    job_type: Literal[JobType.PRIME_SIEVE]
    params: PrimeSieveParams


class SortingJob(_JobSubmission):
    job_type: Literal[JobType.SORTING]
    params: SortingParams


JobSubmission = Annotated[
    MatrixMultiplicationJob | PrimeSieveJob | SortingJob,
    Field(discriminator="job_type"),
]

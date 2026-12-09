import pytest
from pydantic import TypeAdapter, ValidationError

from neuralflow.jobs.validation import (
    MAX_MATRIX_DIMENSION,
    MAX_PRIME_LIMIT,
    MAX_SORT_VALUES,
    JobSubmission,
)

submission_adapter = TypeAdapter(JobSubmission)


def test_matrix_multiplication_job_accepts_compatible_matrices():
    job = submission_adapter.validate_python(
        {
            "job_type": "matrix_multiplication",
            "params": {"matrix_a": [[1, 2], [3, 4]], "matrix_b": [[5], [6]]},
        }
    )

    assert job.params.matrix_a == [[1.0, 2.0], [3.0, 4.0]]


def test_matrix_multiplication_rejects_incompatible_or_ragged_matrices():
    with pytest.raises(ValidationError):
        submission_adapter.validate_python(
            {
                "job_type": "matrix_multiplication",
                "params": {"matrix_a": [[1, 2]], "matrix_b": [[3, 4]]},
            }
        )
    with pytest.raises(ValidationError):
        submission_adapter.validate_python(
            {
                "job_type": "matrix_multiplication",
                "params": {"matrix_a": [[1], [2, 3]], "matrix_b": [[4], [5], [6]]},
            }
        )


def test_matrix_dimension_bound_is_enforced():
    matrix = [[1] * (MAX_MATRIX_DIMENSION + 1)]

    with pytest.raises(ValidationError):
        submission_adapter.validate_python(
            {
                "job_type": "matrix_multiplication",
                "params": {"matrix_a": matrix, "matrix_b": [[1]]},
            }
        )


def test_prime_sieve_and_sorting_bounds_are_enforced():
    valid_prime = submission_adapter.validate_python(
        {"job_type": "prime_sieve", "params": {"limit": MAX_PRIME_LIMIT}}
    )
    valid_sort = submission_adapter.validate_python(
        {"job_type": "sorting", "params": {"values": [1] * MAX_SORT_VALUES}}
    )

    assert valid_prime.params.limit == MAX_PRIME_LIMIT
    assert len(valid_sort.params.values) == MAX_SORT_VALUES

    with pytest.raises(ValidationError):
        submission_adapter.validate_python(
            {"job_type": "prime_sieve", "params": {"limit": MAX_PRIME_LIMIT + 1}}
        )
    with pytest.raises(ValidationError):
        submission_adapter.validate_python(
            {"job_type": "sorting", "params": {"values": [1] * (MAX_SORT_VALUES + 1)}}
        )


def test_job_submission_rejects_extra_fields_and_unknown_job_types():
    with pytest.raises(ValidationError):
        submission_adapter.validate_python(
            {
                "job_type": "prime_sieve",
                "params": {"limit": 10},
                "arbitrary_code": "print('no')",
            }
        )
    with pytest.raises(ValidationError):
        submission_adapter.validate_python(
            {"job_type": "execute_code", "params": {"source": "print('no')"}}
        )

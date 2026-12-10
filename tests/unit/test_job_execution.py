import pytest

from neuralflow.jobs.types import JobType
from neuralflow.workers.execution import (
    JobExecutionCancelled,
    JobExecutionError,
    JobExecutionTimeout,
    execute_job,
    run_in_child_process,
)


def test_matrix_multiplication_handler_returns_bounded_matrix_result():
    result = execute_job(
        JobType.MATRIX_MULTIPLICATION,
        {"matrix_a": [[1, 2], [3, 4]], "matrix_b": [[5], [6]]},
    )

    assert result == {"rows": 2, "columns": 1, "values": [[17], [39]]}


def test_prime_sieve_and_sort_handlers():
    assert execute_job(JobType.PRIME_SIEVE, {"limit": 10}) == {
        "limit": 10,
        "primes": [2, 3, 5, 7],
    }
    assert execute_job(JobType.SORTING, {"values": [3, -1, 2]}) == {"values": [-1, 2, 3]}


def test_handlers_revalidate_persisted_parameters():
    with pytest.raises(ValueError):
        execute_job(JobType.PRIME_SIEVE, {"limit": 10_000_000})


def test_job_runs_in_a_spawned_child_process():
    result = run_in_child_process(
        JobType.SORTING,
        {"values": [4, 1, 3]},
        timeout_seconds=10,
        poll_interval_seconds=0.02,
    )

    assert result == {"values": [1, 3, 4]}


def test_child_process_reports_handler_errors():
    with pytest.raises(JobExecutionError, match="greater than or equal to 2"):
        run_in_child_process(
            JobType.PRIME_SIEVE,
            {"limit": 1},
            timeout_seconds=10,
            poll_interval_seconds=0.02,
        )


def test_child_process_is_terminated_when_deadline_is_exhausted():
    with pytest.raises(JobExecutionTimeout):
        run_in_child_process(
            JobType.PRIME_SIEVE,
            {"limit": 1_000_000},
            timeout_seconds=0.000001,
        )


def test_child_process_is_terminated_when_running_job_is_cancelled():
    with pytest.raises(JobExecutionCancelled, match="job was cancelled"):
        run_in_child_process(
            JobType.PRIME_SIEVE,
            {"limit": 1_000_000},
            timeout_seconds=10,
            should_cancel=lambda: True,
            poll_interval_seconds=0.01,
        )

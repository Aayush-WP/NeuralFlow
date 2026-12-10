"""Bounded MVP job handlers and killable child-process execution."""

from __future__ import annotations

import math
import multiprocessing
import time
from collections.abc import Callable
from multiprocessing.connection import Connection
from typing import Any

from neuralflow.jobs.types import JobType
from neuralflow.jobs.validation import (
    MatrixMultiplicationParams,
    PrimeSieveParams,
    SortingParams,
)


class JobExecutionError(RuntimeError):
    """Raised when a built-in job handler fails."""


class JobExecutionTimeout(JobExecutionError):
    """Raised when a child process exceeds its execution deadline."""


class JobExecutionCancelled(JobExecutionError):
    """Raised when the persisted job is cancelled during execution."""


def execute_job(job_type: JobType, params: dict[str, Any]) -> dict[str, Any]:
    """Validate and execute one of the fixed, bounded MVP job types."""

    if job_type is JobType.MATRIX_MULTIPLICATION:
        validated = MatrixMultiplicationParams.model_validate(params)
        result = [
            [
                sum(a_value * validated.matrix_b[k][column] for k, a_value in enumerate(row))
                for column in range(len(validated.matrix_b[0]))
            ]
            for row in validated.matrix_a
        ]
        return {
            "rows": len(result),
            "columns": len(result[0]),
            "values": result,
        }

    if job_type is JobType.PRIME_SIEVE:
        validated = PrimeSieveParams.model_validate(params)
        return {"limit": validated.limit, "primes": _primes_up_to(validated.limit)}

    if job_type is JobType.SORTING:
        validated = SortingParams.model_validate(params)
        return {"values": sorted(validated.values)}

    raise ValueError(f"unsupported job type: {job_type}")


def run_in_child_process(
    job_type: JobType,
    params: dict[str, Any],
    timeout_seconds: float,
    should_cancel: Callable[[], bool] = lambda: False,
    heartbeat: Callable[[], None] = lambda: None,
    poll_interval_seconds: float = 0.2,
) -> dict[str, Any]:
    """Run one validated handler in a spawned process with timeout/cancel checks."""

    if timeout_seconds <= 0:
        raise ValueError("timeout_seconds must be positive")

    context = multiprocessing.get_context("spawn")
    receive_connection, send_connection = context.Pipe(duplex=False)
    process = context.Process(
        target=_child_entry,
        args=(send_connection, job_type.value, params),
        daemon=False,
    )
    started_at = time.monotonic()
    next_heartbeat = started_at
    process.start()
    send_connection.close()

    try:
        if time.monotonic() - started_at >= timeout_seconds:
            _stop_process(process)
            raise JobExecutionTimeout(f"job execution exceeded {timeout_seconds:g} seconds")
        while process.is_alive():
            if should_cancel():
                _stop_process(process)
                raise JobExecutionCancelled("job was cancelled")
            now = time.monotonic()
            if now - started_at >= timeout_seconds:
                _stop_process(process)
                raise JobExecutionTimeout(f"job execution exceeded {timeout_seconds:g} seconds")
            if receive_connection.poll():
                break
            if now >= next_heartbeat:
                heartbeat()
                next_heartbeat = now + max(poll_interval_seconds, 1.0)
            process.join(min(poll_interval_seconds, timeout_seconds - (now - started_at)))

        if receive_connection.poll():
            outcome, payload = receive_connection.recv()
            process.join()
            if outcome == "completed":
                return payload
            raise JobExecutionError(payload)

        process.join()
        raise JobExecutionError(f"job child exited without a result (exit code {process.exitcode})")
    except EOFError as exc:
        process.join()
        raise JobExecutionError("job child exited without a result") from exc
    finally:
        receive_connection.close()
        send_connection.close()
        if process.is_alive():
            _stop_process(process)


def _child_entry(connection: Connection, job_type_value: str, params: dict[str, Any]) -> None:
    try:
        result = execute_job(JobType(job_type_value), params)
        connection.send(("completed", result))
    except Exception as exc:
        connection.send(("failed", _format_error(exc)))
    finally:
        connection.close()


def _primes_up_to(limit: int) -> list[int]:
    sieve = bytearray(b"\x01") * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for candidate in range(2, math.isqrt(limit) + 1):
        if sieve[candidate]:
            first_multiple = candidate * candidate
            count = ((limit - first_multiple) // candidate) + 1
            sieve[first_multiple : limit + 1 : candidate] = b"\x00" * count
    return [value for value, is_prime in enumerate(sieve) if is_prime]


def _format_error(error: Exception) -> str:
    message = f"{type(error).__name__}: {error}".strip()
    return message[:2000]


def _stop_process(process: multiprocessing.Process) -> None:
    if process.is_alive():
        process.terminate()
        process.join(timeout=2)
    if process.is_alive():
        process.kill()
        process.join(timeout=2)

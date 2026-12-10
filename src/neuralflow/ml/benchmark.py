"""Measure fixed-seed MVP traces and replay them against scheduling policies."""

from __future__ import annotations

import argparse
import json
import math
import platform
import random
import statistics
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from neuralflow.jobs.models import Job
from neuralflow.jobs.types import JobType
from neuralflow.ml.runtime_model import RuntimeMeasurement, RuntimeModel
from neuralflow.scheduler.policies import (
    LeastLoaded,
    MlEarliestCompletion,
    RoundRobin,
    WorkerPolicy,
)
from neuralflow.workers.execution import run_in_child_process

WORKLOAD_GENERATION_VERSION = 1
DEFAULT_REPETITIONS = 5
CALIBRATION_SIZES: dict[JobType, tuple[int, ...]] = {
    JobType.MATRIX_MULTIPLICATION: (2, 4, 8, 12, 20, 32, 48, 64),
    JobType.PRIME_SIEVE: (100, 1_000, 10_000, 50_000, 150_000, 400_000, 700_000, 1_000_000),
    JobType.SORTING: (100, 500, 2_000, 5_000, 15_000, 35_000, 70_000, 100_000),
}
WORKLOADS = ("uniform-small", "mixed-high-variance", "bursty")


@dataclass(frozen=True)
class TraceItem:
    """One generated job with a measured isolated execution duration."""

    item_id: str
    job_type: JobType
    params: dict[str, Any]
    size_index: int
    seed: int
    arrival_ms: float
    measured_service_ms: float | None = None


def build_params(job_type: JobType, size: int, seed: int) -> dict[str, Any]:
    """Generate deterministic bounded parameters from a workload descriptor."""

    rng = random.Random(seed)
    if job_type is JobType.MATRIX_MULTIPLICATION:
        matrix_a = [[float(rng.randrange(-5, 6)) for _ in range(size)] for _ in range(size)]
        matrix_b = [[float(rng.randrange(-5, 6)) for _ in range(size)] for _ in range(size)]
        return {"matrix_a": matrix_a, "matrix_b": matrix_b}
    if job_type is JobType.PRIME_SIEVE:
        return {"limit": size}
    if job_type is JobType.SORTING:
        return {"values": [float(rng.randrange(-1_000_000, 1_000_001)) for _ in range(size)]}
    raise ValueError(f"unsupported benchmark job type: {job_type}")


def generate_calibration_items(seed: int) -> list[TraceItem]:
    """Create a measured training corpus spanning every bounded job type."""

    calibration: list[TraceItem] = []
    index = 0
    for job_type in JobType:
        for size_index, size in enumerate(CALIBRATION_SIZES[job_type]):
            task_seed = _task_seed(seed, index)
            calibration.append(
                TraceItem(
                    item_id=f"calibration-{index:04d}",
                    job_type=job_type,
                    params=build_params(job_type, size, task_seed),
                    size_index=size_index,
                    seed=task_seed,
                    arrival_ms=0.0,
                )
            )
            index += 1
    return calibration


def generate_trace(seed: int, workload: str, job_count: int) -> list[TraceItem]:
    """Generate the same bounded trace whenever seed/workload/count match."""

    if workload not in WORKLOADS:
        raise ValueError(f"workload must be one of {', '.join(WORKLOADS)}")
    if job_count < 3:
        raise ValueError("job_count must be at least three")

    rng = random.Random(seed)
    job_types = list(JobType) * math.ceil(job_count / len(JobType))
    rng.shuffle(job_types)
    trace: list[TraceItem] = []
    arrival_ms = 0.0
    for index, job_type in enumerate(job_types[:job_count]):
        if workload == "uniform-small":
            size_index = rng.randrange(0, 3)
            if index:
                arrival_ms += rng.uniform(10.0, 40.0)
        elif workload == "mixed-high-variance":
            size_index = rng.randrange(len(CALIBRATION_SIZES[job_type]))
            if index:
                arrival_ms += rng.uniform(0.0, 150.0)
        else:
            size_index = rng.randrange(len(CALIBRATION_SIZES[job_type]))
            if index and index % 5 == 0:
                arrival_ms += rng.uniform(250.0, 600.0)

        task_seed = _task_seed(seed, index)
        size = CALIBRATION_SIZES[job_type][size_index]
        trace.append(
            TraceItem(
                item_id=f"{workload}-{index:04d}",
                job_type=job_type,
                params=build_params(job_type, size, task_seed),
                size_index=size_index,
                seed=task_seed,
                arrival_ms=arrival_ms,
            )
        )
    return trace


def measure_trace(items: list[TraceItem], timeout_seconds: float = 120.0) -> list[TraceItem]:
    """Execute each item once in its own child process and record wall runtime."""

    measured = []
    for item in items:
        started = time.perf_counter()
        run_in_child_process(
            item.job_type,
            item.params,
            timeout_seconds=timeout_seconds,
            poll_interval_seconds=0.01,
        )
        duration_ms = (time.perf_counter() - started) * 1000.0
        measured.append(TraceItem(**{**item.__dict__, "measured_service_ms": duration_ms}))
    return measured


def replay_trace(
    items: list[TraceItem], policy: WorkerPolicy, worker_count: int
) -> dict[str, float]:
    """Simulate one identical arrival trace using only its measured service times."""

    if worker_count < 1:
        raise ValueError("worker_count must be positive")
    worker_ids = [f"worker-{index:02d}" for index in range(worker_count)]
    assigned: dict[str, list[tuple[TraceItem, Job, float, float]]] = {
        worker_id: [] for worker_id in worker_ids
    }
    wait_times: list[float] = []
    decision_time_ns = 0
    total_service_ms = 0.0

    for item in sorted(items, key=lambda trace_item: (trace_item.arrival_ms, trace_item.item_id)):
        if item.measured_service_ms is None:
            raise ValueError("trace must be measured before replay")
        active = {
            worker_id: [record for record in records if record[3] > item.arrival_ms]
            for worker_id, records in assigned.items()
        }
        loads = {worker_id: len(records) for worker_id, records in active.items()}
        backlogs = {
            worker_id: [record[1] for record in records] for worker_id, records in active.items()
        }
        job = Job(job_type=item.job_type, params=item.params)
        started_decision = time.perf_counter_ns()
        worker_id = policy.choose(worker_ids, loads, job, backlogs)
        decision_time_ns += time.perf_counter_ns() - started_decision
        if worker_id is None:
            raise RuntimeError("scheduler policy did not select a worker")

        previous_finish = max((record[3] for record in active[worker_id]), default=item.arrival_ms)
        start_ms = max(item.arrival_ms, previous_finish)
        finish_ms = start_ms + item.measured_service_ms
        assigned[worker_id] = [*active[worker_id], (item, job, start_ms, finish_ms)]
        wait_times.append(start_ms - item.arrival_ms)
        total_service_ms += item.measured_service_ms

    finish_times = [record[3] for records in assigned.values() for record in records]
    first_arrival = min(item.arrival_ms for item in items)
    makespan_ms = max(finish_times) - first_arrival
    return {
        "makespan_ms": makespan_ms,
        "mean_wait_ms": statistics.fmean(wait_times),
        "p95_wait_ms": _percentile(wait_times, 0.95),
        "throughput_jobs_per_second": len(items) / (makespan_ms / 1000.0),
        "worker_utilization_pct": total_service_ms / (makespan_ms * worker_count) * 100.0,
        "scheduler_decision_overhead_ms": decision_time_ns / 1_000_000.0,
    }


def run_benchmark(
    seed: int = 20261210,
    jobs_per_workload: int = 30,
    workers: int = 3,
    repetitions: int = DEFAULT_REPETITIONS,
    timeout_seconds: float = 120.0,
) -> tuple[dict[str, Any], RuntimeModel]:
    """Measure a calibration set, fit a model, and replay three fixed-seed traces."""

    if repetitions < DEFAULT_REPETITIONS:
        raise ValueError(f"repetitions must be at least {DEFAULT_REPETITIONS}")
    if workers < 1:
        raise ValueError("workers must be positive")

    calibration_items = measure_trace(
        generate_calibration_items(_derive_seed(seed, "calibration")), timeout_seconds
    )
    calibration_measurements = [
        RuntimeMeasurement(item.job_type, item.params, item.measured_service_ms or 0.0)
        for item in calibration_items
    ]
    model = RuntimeModel.fit(calibration_measurements, seed=seed)
    policy_factories: dict[str, Any] = {
        "round-robin": RoundRobin,
        "least-loaded": LeastLoaded,
        "ml-earliest-completion": lambda: MlEarliestCompletion(model),
    }
    workload_reports: dict[str, Any] = {}

    for workload in WORKLOADS:
        trace_seed = _derive_seed(seed, workload)
        items = generate_trace(trace_seed, workload, jobs_per_workload)
        trace = measure_trace(items, timeout_seconds)
        policy_reports: dict[str, Any] = {}
        for policy_name, policy_factory in policy_factories.items():
            repetitions_results = [
                replay_trace(trace, policy_factory(), workers) for _ in range(repetitions)
            ]
            policy_reports[policy_name] = {
                "repetitions": repetitions_results,
                "mean": {
                    metric: statistics.fmean(result[metric] for result in repetitions_results)
                    for metric in repetitions_results[0]
                },
                "median_makespan_ms": statistics.median(
                    result["makespan_ms"] for result in repetitions_results
                ),
            }
        baseline = policy_reports["least-loaded"]["median_makespan_ms"]
        for report in policy_reports.values():
            report["makespan_change_vs_least_loaded_pct"] = (
                (report["median_makespan_ms"] / baseline) - 1.0
            ) * 100.0
        workload_reports[workload] = {
            "seed": trace_seed,
            "job_count": len(trace),
            "trace": [_trace_descriptor(item) for item in trace],
            "policies": policy_reports,
        }

    report = {
        "report_version": 1,
        "benchmark_mode": "measured-service-time-discrete-event-replay",
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "seed": seed,
        "workload_generation_version": WORKLOAD_GENERATION_VERSION,
        "repetitions_per_policy": repetitions,
        "worker_count": workers,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "logical_cpu_count": __import__("os").cpu_count(),
        },
        "calibration": {
            "seed": _derive_seed(seed, "calibration"),
            "sample_count": len(calibration_items),
            "model_sample_counts": model.sample_counts(),
            "measurements": [_trace_descriptor(item) for item in calibration_items],
        },
        "workloads": workload_reports,
        "interpretation": (
            "Service times were measured by running each fixed built-in job once in a spawned "
            "child process. Policies replayed the same arrivals and measured service times. The "
            "does not claim to model concurrent CPU contention or networked workers."
        ),
    }
    return report, model


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Measure and replay NeuralFlow scheduler workloads"
    )
    parser.add_argument("--seed", type=int, default=20261210)
    parser.add_argument("--jobs-per-workload", type=int, default=30)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--repetitions", type=int, default=DEFAULT_REPETITIONS)
    parser.add_argument("--timeout-seconds", type=float, default=120.0)
    parser.add_argument("--output", default="data/generated/scheduler_benchmark.json")
    parser.add_argument("--model-output", default="models/runtime_model.json")
    args = parser.parse_args()

    report, model = run_benchmark(
        seed=args.seed,
        jobs_per_workload=args.jobs_per_workload,
        workers=args.workers,
        repetitions=args.repetitions,
        timeout_seconds=args.timeout_seconds,
    )
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    model.save(args.model_output)
    print(f"Measured replay report: {output_path}")
    print(f"Measured runtime model: {args.model_output}")
    for workload, workload_report in report["workloads"].items():
        print(f"{workload}:")
        for policy, metrics in workload_report["policies"].items():
            print(
                f"  {policy}: median makespan {metrics['median_makespan_ms']:.2f} ms; "
                f"change vs least-loaded {metrics['makespan_change_vs_least_loaded_pct']:+.2f}%"
            )


def _trace_descriptor(item: TraceItem) -> dict[str, Any]:
    from neuralflow.ml.work_features import work_features

    return {
        "item_id": item.item_id,
        "job_type": item.job_type.value,
        "size_index": item.size_index,
        "seed": item.seed,
        "work_features": work_features(item.job_type, item.params),
        "arrival_ms": item.arrival_ms,
        "measured_service_ms": item.measured_service_ms,
    }


def _task_seed(seed: int, index: int) -> int:
    return _derive_seed(seed, str(index))


def _derive_seed(seed: int, label: str) -> int:
    return random.Random(f"neuralflow:{seed}:{label}").getrandbits(64)


def _percentile(values: list[float], quantile: float) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil(quantile * len(ordered)) - 1)
    return ordered[index]


if __name__ == "__main__":
    main()

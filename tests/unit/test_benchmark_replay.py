from neuralflow.ml.benchmark import generate_trace, replay_trace
from neuralflow.scheduler.policies import LeastLoaded, RoundRobin


def test_fixed_seed_workload_generation_replays_identical_inputs():
    first = generate_trace(seed=1234, workload="mixed-high-variance", job_count=12)
    second = generate_trace(seed=1234, workload="mixed-high-variance", job_count=12)

    assert first == second
    assert {item.job_type.value for item in first} == {
        "matrix_multiplication",
        "prime_sieve",
        "sorting",
    }


def test_measured_trace_replay_returns_scheduler_metrics():
    trace = generate_trace(seed=1234, workload="uniform-small", job_count=9)
    measured = [type(item)(**{**item.__dict__, "measured_service_ms": 10.0}) for item in trace]

    round_robin = replay_trace(measured, RoundRobin(), worker_count=3)
    least_loaded = replay_trace(measured, LeastLoaded(), worker_count=3)

    assert round_robin["makespan_ms"] > 0
    assert round_robin["throughput_jobs_per_second"] > 0
    assert 0 <= round_robin["worker_utilization_pct"] <= 100
    assert least_loaded["makespan_ms"] > 0

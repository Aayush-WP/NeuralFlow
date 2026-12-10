from neuralflow.scheduler.policies import LeastLoaded, RoundRobin, SchedulingPolicy, make_policy


def test_round_robin_selects_workers_in_stable_cycle():
    policy = RoundRobin()
    workers = ["worker-c", "worker-a", "worker-b"]

    assert [policy.choose(workers, {}) for _ in range(5)] == [
        "worker-a",
        "worker-b",
        "worker-c",
        "worker-a",
        "worker-b",
    ]


def test_round_robin_returns_none_without_workers():
    assert RoundRobin().choose([], {}) is None


def test_least_loaded_uses_load_then_worker_id_for_deterministic_ties():
    policy = LeastLoaded()

    assert policy.choose(["worker-c", "worker-b", "worker-a"], {"worker-a": 2}) == "worker-b"
    assert policy.choose(["worker-c", "worker-b"], {"worker-c": 1, "worker-b": 1}) == "worker-b"
    assert policy.choose([], {}) is None


def test_policy_factory_supports_only_mvp_implemented_policies():
    assert isinstance(make_policy(SchedulingPolicy.ROUND_ROBIN), RoundRobin)
    assert isinstance(make_policy("least-loaded"), LeastLoaded)

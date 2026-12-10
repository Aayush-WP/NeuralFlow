from neuralflow.jobs.models import Job
from neuralflow.jobs.types import JobType
from neuralflow.ml.runtime_model import RuntimeMeasurement, RuntimeModel
from neuralflow.scheduler.policies import LeastLoaded, MlEarliestCompletion, make_policy


def _model():
    return RuntimeModel.fit(
        [
            RuntimeMeasurement(JobType.PRIME_SIEVE, {"limit": limit}, float(limit))
            for limit in (2, 10, 100, 1_000, 10_000)
        ],
        seed=4,
    )


def test_ml_earliest_completion_accounts_for_predicted_backlog_runtimes():
    policy = MlEarliestCompletion(_model())
    candidate = Job(job_type=JobType.PRIME_SIEVE, params={"limit": 10})
    backlogs = {
        "worker-a": [Job(job_type=JobType.PRIME_SIEVE, params={"limit": 10_000})],
        "worker-b": [Job(job_type=JobType.PRIME_SIEVE, params={"limit": 2})],
    }

    selected = policy.choose(
        ["worker-a", "worker-b"],
        {"worker-a": 1, "worker-b": 1},
        candidate,
        backlogs,
    )

    assert selected == "worker-b"


def test_ml_policy_uses_least_loaded_when_candidate_type_has_no_model():
    policy = MlEarliestCompletion(_model())
    candidate = Job(job_type=JobType.SORTING, params={"values": [3.0, 1.0]})

    selected = policy.choose(
        ["worker-a", "worker-b"],
        {"worker-a": 2, "worker-b": 0},
        candidate,
        {"worker-a": [], "worker-b": []},
    )

    assert selected == "worker-b"


def test_missing_model_falls_back_to_least_loaded_policy():
    policy = make_policy("ml-earliest-completion")

    assert isinstance(policy, LeastLoaded)

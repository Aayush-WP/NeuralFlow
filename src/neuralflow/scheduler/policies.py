"""Infrastructure-independent worker selection policies."""

from collections.abc import Mapping, Sequence
from enum import StrEnum
from typing import Protocol

from neuralflow.jobs.models import Job
from neuralflow.ml.runtime_model import RuntimeModel


class SchedulingPolicy(StrEnum):
    """MVP scheduling policies supported by the scheduler process."""

    ROUND_ROBIN = "round-robin"
    LEAST_LOADED = "least-loaded"
    ML_EARLIEST_COMPLETION = "ml-earliest-completion"


class WorkerPolicy(Protocol):
    """Selection contract shared by policies and the benchmark replay runner."""

    def choose(
        self,
        workers: Sequence[str],
        loads: Mapping[str, int],
        candidate_job: Job | None = None,
        backlogs: Mapping[str, Sequence[Job]] | None = None,
    ) -> str | None: ...

    def predict_runtime_ms(self, job: Job) -> float | None: ...


class RoundRobin:
    """Select available workers in a stable cyclic order."""

    def __init__(self) -> None:
        self._next_index = 0

    def choose(
        self,
        workers: Sequence[str],
        _loads: Mapping[str, int],
        _candidate_job: Job | None = None,
        _backlogs: Mapping[str, Sequence[Job]] | None = None,
    ) -> str | None:
        ordered = sorted(workers)
        if not ordered:
            return None
        worker_id = ordered[self._next_index % len(ordered)]
        self._next_index = (self._next_index + 1) % len(ordered)
        return worker_id

    def predict_runtime_ms(self, _job: Job) -> float | None:
        return None


class LeastLoaded:
    """Select the available worker with fewest assigned and running jobs."""

    def choose(
        self,
        workers: Sequence[str],
        loads: Mapping[str, int],
        _candidate_job: Job | None = None,
        _backlogs: Mapping[str, Sequence[Job]] | None = None,
    ) -> str | None:
        if not workers:
            return None
        return min(workers, key=lambda worker_id: (loads.get(worker_id, 0), worker_id))

    def predict_runtime_ms(self, _job: Job) -> float | None:
        return None


class MlEarliestCompletion:
    """Choose the worker with the smallest measured-model estimate for its backlog."""

    def __init__(self, model: RuntimeModel, fallback: LeastLoaded | None = None):
        self.model = model
        self.fallback = fallback or LeastLoaded()

    def choose(
        self,
        workers: Sequence[str],
        loads: Mapping[str, int],
        candidate_job: Job | None = None,
        backlogs: Mapping[str, Sequence[Job]] | None = None,
    ) -> str | None:
        if not workers:
            return None
        if candidate_job is None or backlogs is None:
            return self.fallback.choose(workers, loads)
        candidate_runtime = self.predict_runtime_ms(candidate_job)
        if candidate_runtime is None:
            return self.fallback.choose(workers, loads)

        predicted_finish: dict[str, float] = {}
        for worker_id in workers:
            backlog_runtime = 0.0
            for job in backlogs.get(worker_id, ()):
                prediction = self.predict_runtime_ms(job)
                if prediction is None:
                    return self.fallback.choose(workers, loads)
                backlog_runtime += prediction
            predicted_finish[worker_id] = backlog_runtime + candidate_runtime
        return min(workers, key=lambda worker_id: (predicted_finish[worker_id], worker_id))

    def predict_runtime_ms(self, job: Job) -> float | None:
        """Return the model estimate for this job, when its type is supported."""

        return self.model.predict(job.job_type, job.params)


def make_policy(
    policy: SchedulingPolicy | str, model: RuntimeModel | None = None
) -> RoundRobin | LeastLoaded | MlEarliestCompletion:
    """Construct one of the implemented MVP worker selection policies."""

    selected = SchedulingPolicy(policy)
    if selected is SchedulingPolicy.ROUND_ROBIN:
        return RoundRobin()
    if selected is SchedulingPolicy.ML_EARLIEST_COMPLETION and model is not None:
        return MlEarliestCompletion(model)
    return LeastLoaded()

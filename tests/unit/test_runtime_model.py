import json

import pytest

from neuralflow.jobs.types import JobType
from neuralflow.ml.runtime_model import RuntimeMeasurement, RuntimeModel


def _prime_measurements():
    measurements = []
    for limit in (2, 10, 50, 200, 1000, 5000):
        measurements.append(
            RuntimeMeasurement(
                JobType.PRIME_SIEVE,
                {"limit": limit},
                duration_ms=1.5 + limit**0.35,
            )
        )
    return measurements


def test_random_forest_fits_measured_runtime_samples_and_predicts_positive_duration():
    model = RuntimeModel.fit(_prime_measurements(), seed=10)

    prediction = model.predict(JobType.PRIME_SIEVE, {"limit": 300})

    assert prediction is not None
    assert prediction > 0
    assert model.sample_counts() == {"prime_sieve": 6}


def test_runtime_model_round_trips_json_without_executable_serialization(tmp_path):
    model = RuntimeModel.fit(_prime_measurements(), seed=11)
    path = tmp_path / "runtime_model.json"

    model.save(path)
    loaded = RuntimeModel.load(path)

    assert loaded is not None
    assert loaded.sample_counts() == model.sample_counts()
    assert loaded.predict(JobType.PRIME_SIEVE, {"limit": 200}) == model.predict(
        JobType.PRIME_SIEVE, {"limit": 200}
    )
    assert json.loads(path.read_text())["algorithm"] == "bootstrap-random-forest-regressor"


def test_runtime_model_rejects_insufficient_samples():
    measurements = _prime_measurements()[:3]

    with pytest.raises(ValueError, match="at least 5 measured samples"):
        RuntimeModel.fit(measurements)


def test_runtime_model_load_returns_none_for_missing_or_invalid_file(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text('{"format_version":99}')

    assert RuntimeModel.load(path) is None
    assert RuntimeModel.load(tmp_path / "missing.json") is None

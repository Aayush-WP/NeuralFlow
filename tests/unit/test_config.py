from neuralflow.config import Settings


def test_settings_load_neuralflow_environment_variables(monkeypatch):
    monkeypatch.setenv("NEURALFLOW_APP_NAME", "Test NeuralFlow")
    monkeypatch.setenv("NEURALFLOW_ENVIRONMENT", "test")
    monkeypatch.setenv("NEURALFLOW_DEBUG", "true")

    settings = Settings()

    assert settings.app_name == "Test NeuralFlow"
    assert settings.environment == "test"
    assert settings.debug is True


def test_settings_have_local_development_defaults():
    settings = Settings(_env_file=None)

    assert settings.app_name == "NeuralFlow"
    assert settings.environment == "development"
    assert settings.debug is False

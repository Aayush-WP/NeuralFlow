"""Uvicorn entry point for NeuralFlow."""

from neuralflow.api.app import create_app

app = create_app()

from unittest.mock import Mock

from fastapi.testclient import TestClient

from asi_project.api import app as api


def test_healthz_is_public_and_model_loads_once(monkeypatch):
    monkeypatch.setenv("PERSISTENCE_MODE", "disabled")
    monkeypatch.setenv("MODEL_PATH", "test-package")
    monkeypatch.setenv("API_KEY", "test-key")

    metadata = {"model_name": "autogluon_medium_60s", "git_sha": "399395e123"}
    loader = Mock(return_value=(object(), metadata))
    monkeypatch.setattr(api, "load_model_package", loader)

    with TestClient(api.app) as client:
        for _ in range(2):
            response = client.get("/healthz")
            assert response.status_code == 200
            assert response.json() == {
                "status": "ok",
                "model_version": "autogluon_medium_60s@399395e",
                "persistence": "disabled",
            }

    loader.assert_called_once_with("test-package")

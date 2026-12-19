from unittest.mock import Mock

from fastapi.testclient import TestClient

from asi_project.api import app as api


def test_healthz_is_public_and_model_loads_once(monkeypatch):
    monkeypatch.setenv("PERSISTENCE_MODE", "disabled")
    monkeypatch.setenv("MODEL_PATH", "test-package")
    monkeypatch.setenv("API_KEY", "test-key")

    loader = Mock(return_value=(object(), {"git_sha": "abc123"}))
    monkeypatch.setattr(api, "load_model_package", loader)

    with TestClient(api.app) as client:
        for _ in range(2):
            response = client.get("/healthz")
            assert response.status_code == 200
            assert response.json() == {
                "status": "ok",
                "model_version": "abc123",
                "persistence": "disabled",
            }

    loader.assert_called_once_with("test-package")

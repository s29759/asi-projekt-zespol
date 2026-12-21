from pathlib import Path
from unittest.mock import Mock

import pandas as pd
from fastapi.testclient import TestClient

from asi_project.api import app as api
from asi_project.api.schemas import PredictRequest


def test_predict(monkeypatch):
    monkeypatch.setenv("PERSISTENCE_MODE", "disabled")
    monkeypatch.setenv("API_KEY", "test-key")

    sample_path = Path(__file__).resolve().parents[2] / "data/01_raw/sample.csv"
    row = pd.read_csv(sample_path, nrows=1).iloc[0].to_dict()
    features = [field.alias for field in PredictRequest.model_fields.values()]
    payload = {feature: int(row[feature]) for feature in features}

    model = Mock()
    model.predict.return_value = [1]
    model.predict_proba.return_value = pd.DataFrame({1: [0.8], 0: [0.2]})
    metadata = {
        "model_name": "autogluon_medium_60s",
        "git_sha": "399395e123",
        "features": features,
        "positive_class": "1",
    }
    monkeypatch.setattr(api, "load_model_package", Mock(return_value=(model, metadata)))

    with TestClient(api.app) as client:
        headers = {"X-API-Key": "test-key"}
        response = client.post("/predict", json=payload, headers=headers)
        assert response.status_code == 200
        assert response.json() == {
            "label": 1,
            "churn_probability": 0.8,
            "model_version": "autogluon_medium_60s@399395e",
        }

        assert client.post("/predict", json={}, headers=headers).status_code == 422
        assert client.post("/predict", json=payload).status_code == 401

        assert client.post("/predict", json={}).status_code == 401

        wrong_headers = {"X-API-Key": "wrong"}
        assert client.post("/predict", json={}, headers=wrong_headers).status_code == 401
        assert client.post("/predict", json=payload, headers=wrong_headers).status_code == 401

    model.predict.assert_called_once()

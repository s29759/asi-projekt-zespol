from __future__ import annotations

import pytest
from pydantic import ValidationError

from asi_project.auth import verify_api_key
from asi_project.settings import get_settings


def test_get_settings_defaults(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.chdir(tmp_path)  # bez lokalnego .env, który nadpisałby wartości domyślne
    monkeypatch.delenv("API_KEY", raising=False)
    monkeypatch.delenv("PERSISTENCE_MODE", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("MODEL_PATH", raising=False)

    settings = get_settings()
    assert settings.api_key == ""
    assert settings.persistence_mode == "sql"
    assert settings.is_sql_enabled is True
    assert settings.database_url == "sqlite:///data/predictions.db"
    assert settings.model_path == "models/production"


def test_get_settings_disabled_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PERSISTENCE_MODE", "disabled")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("MODEL_PATH", "/tmp/model")

    settings = get_settings()
    assert settings.persistence_mode == "disabled"
    assert settings.is_sql_enabled is False
    assert settings.database_url == "sqlite:///:memory:"
    assert settings.model_path == "/tmp/model"


def test_get_settings_invalid_persistence_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PERSISTENCE_MODE", "mongo")
    with pytest.raises(ValidationError, match="persistence_mode"):
        get_settings()


def test_verify_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("API_KEY", "secret-123")
    assert verify_api_key("secret-123") is True
    assert verify_api_key("wrong-key") is False
    assert verify_api_key("") is False
    assert verify_api_key(None) is False


def test_verify_api_key_empty_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("API_KEY", "")
    assert verify_api_key("secret-123") is False
    assert verify_api_key("") is False

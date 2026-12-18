"""Konfiguracja startowa projektu Kedro (Sprint 2).

Logika przetwarzania pozostaje w ``data.py`` i ``model.py``.
"""

from __future__ import annotations

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

try:
    from kedro.config import OmegaConfigLoader

    CONFIG_LOADER_CLASS = OmegaConfigLoader
except ImportError:
    CONFIG_LOADER_CLASS = None  # type: ignore[assignment]

CONFIG_LOADER_ARGS = {
    "base_env": "base",
    "default_run_env": "local",
    # Nadpisanie pojedynczej ścieżki w conf/ci/catalog.yml nie powinno usuwać
    # pozostałych definicji Dataset z conf/base/catalog.yml.
    "merge_strategy": {"catalog": "soft", "parameters": "soft"},
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    api_key: str = ""
    persistence_mode: Literal["sql", "disabled"] = "sql"
    database_url: str = "sqlite:///data/predictions.db"
    model_path: str = "models/production"

    @property
    def is_sql_enabled(self) -> bool:
        return self.persistence_mode == "sql"


def get_settings() -> Settings:
    return Settings()

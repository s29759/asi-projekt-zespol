from __future__ import annotations

import json
import logging

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from asi_project.api.repository import PredictionRecord, PredictionRepository


def test_sql_mode_saves_record(tmp_path):
    db_path = tmp_path / "predictions.db"
    repository = PredictionRepository("sql", f"sqlite:///{db_path}")

    repository.save({"Age": 30}, 1, 0.83, "medium_60s")

    with Session(repository.engine) as session:
        records = session.scalars(select(PredictionRecord)).all()

    assert len(records) == 1
    record = records[0]
    assert json.loads(record.payload) == {"Age": 30}
    assert record.label == 1
    assert record.churn_probability == pytest.approx(0.83)
    assert record.model_version == "medium_60s"
    assert record.created_at is not None


def test_disabled_mode_saves_nothing():
    repository = PredictionRepository("disabled")

    repository.save({"Age": 30}, 0, 0.12, "medium_60s")

    assert repository.engine is None


def test_unknown_mode_raises():
    with pytest.raises(ValueError, match="Nieznany tryb persistence"):
        PredictionRepository("sqll")


def test_save_writes_one_json_log_line(caplog):
    repository = PredictionRepository("disabled")

    with caplog.at_level(logging.INFO, logger="asi_project.predictions"):
        repository.save({"Age": 30}, 1, 0.83, "medium_60s")

    assert len(caplog.records) == 1
    entry = json.loads(caplog.records[0].getMessage())
    assert entry["event"] == "prediction"
    assert entry["label"] == 1
    assert entry["churn_probability"] == pytest.approx(0.83)
    assert entry["model_version"] == "medium_60s"
    assert entry["persistence"] == "disabled"
    assert set(entry) == {
        "event",
        "timestamp",
        "label",
        "churn_probability",
        "model_version",
        "persistence",
    }

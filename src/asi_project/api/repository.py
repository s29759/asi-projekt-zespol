from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime, Float, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

PERSISTENCE_MODES = ("sql", "disabled")
logger = logging.getLogger("asi_project.predictions")
if not logger.handlers:
    _handler = logging.StreamHandler(sys.stdout)
    _handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_handler)
    logger.setLevel(logging.INFO)


class Base(DeclarativeBase):
    pass


class PredictionRecord(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
    )
    payload: Mapped[str] = mapped_column(Text)
    label: Mapped[int] = mapped_column(Integer)
    churn_probability: Mapped[float] = mapped_column(Float)
    model_version: Mapped[str] = mapped_column(String(100))


def log_prediction(
    *,
    label: int,
    churn_probability: float,
    model_version: str,
    persistence: str,
) -> None:
    entry = {
        "event": "prediction",
        "timestamp": datetime.now(UTC).isoformat(),
        "label": int(label),
        "churn_probability": float(churn_probability),
        "model_version": model_version,
        "persistence": persistence,
    }
    logger.info(json.dumps(entry))


class PredictionRepository:
    def __init__(self, mode: str, database_url: str | None = None) -> None:
        if mode not in PERSISTENCE_MODES:
            raise ValueError(f"Nieznany tryb persistence {mode!r}; dozwolone: {PERSISTENCE_MODES}.")
        self.mode = mode
        self.engine = None

        if mode == "sql":
            self.engine = create_engine(database_url)
            Base.metadata.create_all(self.engine)

    def save(
        self,
        payload: dict[str, Any],
        label: int,
        churn_probability: float,
        model_version: str,
    ) -> None:
        log_prediction(
            label=label,
            churn_probability=churn_probability,
            model_version=model_version,
            persistence=self.mode,
        )

        if self.mode == "disabled":
            return

        record = PredictionRecord(
            payload=json.dumps(payload),
            label=int(label),
            churn_probability=float(churn_probability),
            model_version=model_version,
        )
        with Session(self.engine) as session:
            session.add(record)
            session.commit()

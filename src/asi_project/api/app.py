from contextlib import asynccontextmanager
from typing import Annotated

import pandas as pd
from fastapi import Depends, FastAPI, Header, HTTPException, Request

from asi_project.api.repository import PredictionRepository
from asi_project.api.schemas import PredictRequest, PredictResponse
from asi_project.auth import API_KEY_HEADER, verify_api_key
from asi_project.data import normalize_input
from asi_project.model_package import load_model_package
from asi_project.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    model, metadata = load_model_package(settings.model_path)
    app.state.settings = settings
    app.state.model = model
    app.state.model_metadata = metadata
    app.state.model_version = f"{metadata['model_name']}@{metadata['git_sha'][:7]}"
    app.state.repository = PredictionRepository(
        mode=settings.persistence_mode,
        database_url=settings.database_url,
    )
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/healthz")
def healthz(request: Request):
    state = request.app.state
    return {
        "status": "ok",
        "model_version": state.model_version,
        "persistence": state.settings.persistence_mode,
    }


def require_api_key(
    api_key: Annotated[str | None, Header(alias=API_KEY_HEADER)] = None,
) -> None:
    if not verify_api_key(api_key):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


@app.post("/predict", response_model=PredictResponse, dependencies=[Depends(require_api_key)])
def predict(payload: PredictRequest, request: Request):
    state = request.app.state
    metadata = state.model_metadata
    values = payload.model_dump(by_alias=True)
    features = normalize_input(pd.DataFrame([values])).loc[:, metadata["features"]]

    predictions = state.model.predict(features)
    label = int(predictions[0])
    probabilities = state.model.predict_proba(features)
    positive_class = str(metadata["positive_class"])

    if isinstance(probabilities, pd.DataFrame):
        columns = probabilities.columns
        index = [str(column) for column in columns].index(positive_class)
        churn_probability = float(probabilities.iloc[0, index])
    else:
        classes = state.model.classes_
        index = [str(model_class) for model_class in classes].index(positive_class)
        churn_probability = float(probabilities[0, index])

    response = PredictResponse(
        label=label,
        churn_probability=churn_probability,
        model_version=state.model_version,
    )
    state.repository.save(payload=values, **response.model_dump())
    return response

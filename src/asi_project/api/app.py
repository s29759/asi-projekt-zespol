from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from asi_project.model_package import load_model_package
from asi_project.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    model, metadata = load_model_package(settings.model_path)
    app.state.settings = settings
    app.state.model = model
    app.state.model_version = metadata["git_sha"]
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

"""Czy smoke test API przepuszcza poprawną usługę i łapie zepsutą (bez Dockera i modelu)."""

import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
API_KEY = "test"


def _load_smoke():
    spec = importlib.util.spec_from_file_location(
        "smoke_api", REPO_ROOT / "scripts" / "smoke_api.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


smoke = _load_smoke()


@pytest.fixture
def service():
    """Mała atrapa API. Testy psują ją przez zmianę słownika."""
    state = {"persistence": "disabled", "check_token": True, "probability": 0.25}

    class Handler(BaseHTTPRequestHandler):
        def _reply(self, status, body):
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            body = {"status": "ok", "model_version": "v0", "persistence": state["persistence"]}
            self._reply(200, body)

        def do_POST(self):
            payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if state["check_token"] and self.headers.get("X-API-Key") != API_KEY:
                self._reply(401, {})
            elif not payload:
                self._reply(422, {})
            else:
                probability = state["probability"]
                body = {"label": 0, "churn_probability": probability, "model_version": "v0"}
                self._reply(200, body)

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    state["url"] = f"http://127.0.0.1:{server.server_port}"
    yield state
    server.shutdown()
    server.server_close()


def test_payload_ma_dokladnie_cechy_modelu(project_config):
    assert set(smoke.sample_payload()) == set(project_config.model_features)


def test_smoke_przechodzi_dla_poprawnej_uslugi(service):
    smoke.run_smoke(service["url"], API_KEY, expected_persistence="disabled")


def test_smoke_liczy_rekordy_w_trybie_sql(service, monkeypatch):
    service["persistence"] = "sql"
    counts = iter([3, 4])
    monkeypatch.setattr(smoke, "count_records", lambda container: next(counts))
    smoke.run_smoke(service["url"], API_KEY, container="asi-api")


def test_smoke_lapie_brak_zapisu(service, monkeypatch):
    service["persistence"] = "sql"
    monkeypatch.setattr(smoke, "count_records", lambda container: 3)
    with pytest.raises(smoke.SmokeError, match="predykcja zapisana"):
        smoke.run_smoke(service["url"], API_KEY, container="asi-api")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"check_token": False}, "bez tokenu"),
        ({"probability": 1.5}, "churn_probability"),
        ({"persistence": "sql"}, "oczekiwany tryb"),
    ],
)
def test_smoke_lapie_zepsuta_usluge(service, change, message):
    service.update(change)
    with pytest.raises(smoke.SmokeError, match=message):
        smoke.run_smoke(service["url"], API_KEY, expected_persistence="disabled")


def test_obraz_ma_te_sama_wersje_autogluona_co_trening():
    def pin(path):
        lines = (REPO_ROOT / path).read_text(encoding="utf-8").splitlines()
        return next(x.split("==")[1] for x in lines if x.startswith("autogluon.tabular["))

    assert pin("docker/model-requirements.txt") == pin("requirements/preflight-s3.txt")

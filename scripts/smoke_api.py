"""Wspólny smoke test API (od Sprintu 4): /healthz, token, /predict i zapis do bazy.

Używa tylko biblioteki standardowej. Token bierze ze zmiennej API_KEY albo z pliku .env
i nigdy go nie wypisuje.

    python scripts/smoke_api.py --container asi-api --expect-persistence sql
    python scripts/smoke_api.py --url https://... --expect-persistence disabled
"""

import argparse
import csv
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

SAMPLE_PATH = Path("data/01_raw/sample.csv")
NOT_FEATURES = {"Churn", "Customer Value"}  # target i kolumna EXCLUDED

# Uruchamiane w kontenerze: działa tak samo dla SQLite (S4) i Postgresa (S5).
COUNT_CODE = (
    "import os, sqlalchemy as sa; "
    "c = sa.create_engine(os.environ['DATABASE_URL']).connect(); "
    "print(c.execute(sa.text('select count(*) from predictions')).scalar())"
)


class SmokeError(Exception):
    """Usługa nie spełnia kontraktu."""


def check(condition: bool, message: str) -> None:
    if not condition:
        raise SmokeError(message)
    print(f"  OK  {message}")


def read_api_key(env_file: Path) -> str:
    if os.environ.get("API_KEY"):
        return os.environ["API_KEY"]
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "API_KEY" and value.strip():
                return value.strip().strip("\"'")
    raise SmokeError(f"Brak API_KEY w środowisku i w {env_file}")


def sample_payload(path: Path = SAMPLE_PATH) -> dict[str, int]:
    """Pierwszy klient z próbki CI, tylko cechy modelu."""
    with path.open(encoding="utf-8") as file:
        row = next(csv.DictReader(file))
    return {name: int(value) for name, value in row.items() if name not in NOT_FEATURES}


def call(url: str, payload: dict | None = None, api_key: str | None = None) -> tuple[int, dict]:
    """GET bez payloadu, POST z payloadem. Zwraca kod HTTP i JSON odpowiedzi."""
    headers = {"Content-Type": "application/json"}
    if api_key is not None:
        headers["X-API-Key"] = api_key
    data = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(url, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, {}
    except (urllib.error.URLError, OSError) as error:
        raise SmokeError(f"Brak połączenia z {url}: {error}") from error


def count_records(container: str) -> int:
    result = subprocess.run(
        ["docker", "exec", container, "python", "-c", COUNT_CODE],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        details = result.stderr.strip().splitlines() or ["brak szczegółów"]
        raise SmokeError(f"Nie można policzyć rekordów w {container}: {details[-1]}")
    return int(result.stdout)


def run_smoke(
    url: str, api_key: str, expected_persistence: str | None = None, container: str | None = None
) -> None:
    url = url.rstrip("/")
    payload = sample_payload()

    status, health = call(f"{url}/healthz")
    check(status == 200 and health.get("status") == "ok", "/healthz działa bez tokenu")
    check(bool(health.get("model_version")), f"wersja modelu: {health.get('model_version')}")
    mode = health.get("persistence")
    check(mode in {"sql", "disabled"}, f"tryb persistence: {mode}")
    if expected_persistence:
        check(mode == expected_persistence, f"oczekiwany tryb: {expected_persistence}")

    check(call(f"{url}/predict", payload)[0] == 401, "/predict bez tokenu -> 401")
    check(call(f"{url}/predict", payload, "zly-token")[0] == 401, "/predict ze złym tokenem -> 401")
    check(call(f"{url}/predict", {}, api_key)[0] == 422, "/predict z błędnymi danymi -> 422")

    count_db = mode == "sql" and container is not None
    before = count_records(container) if count_db else 0

    status, body = call(f"{url}/predict", payload, api_key)
    check(status == 200, "/predict z poprawnym tokenem -> 200")
    check(str(body.get("label")) in {"0", "1"}, f"label: {body.get('label')}")
    probability = body.get("churn_probability")
    check(
        isinstance(probability, int | float) and 0 <= probability <= 1,
        f"churn_probability: {probability}",
    )
    check(body.get("model_version") == health["model_version"], "ta sama wersja modelu")

    if count_db:
        check(count_records(container) == before + 1, "predykcja zapisana w bazie (+1 rekord)")
    elif mode == "sql":
        raise SmokeError("Tryb sql: podaj --container, żeby sprawdzić zapis rekordu")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--container", help="nazwa kontenera API, do sprawdzenia zapisu w bazie")
    parser.add_argument("--expect-persistence", choices=["sql", "disabled"])
    args = parser.parse_args()

    try:
        api_key = read_api_key(args.env_file)
        run_smoke(args.url, api_key, args.expect_persistence, args.container)
    except SmokeError as error:
        print(f"  BŁĄD  {error}")
        return 1
    print("Smoke test API OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

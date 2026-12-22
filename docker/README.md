# docker/ — obrazy kontenerów

> Scaffold do rozwijania w Sprintach 4 i 5. Dockerfile i Compose piszą zespoły.

| Plik | Sprint | Kontrakt |
|---|---|---|
| `docker/api.Dockerfile` | S4 | obraz API bez condy; wersje bibliotek modelu jak w treningu; port z `$PORT`; bez sekretów i adresów w obrazie |
| `.dockerignore` (katalog główny) | S4 | do obrazu nie trafiają dane, sekrety ani lokalne artefakty |
| `.env.example` (katalog główny) | S4, uzupełniany w S5 | nazwy zmiennych bez prawdziwych wartości |
| `docker/ui.Dockerfile` | S5 | obraz UI bez zależności ML |
| `docker-compose.yml` (katalog główny) | S5 | usługi `api`, `ui` i `db` (Postgres z nazwanym wolumenem), konfiguracja z `.env`, healthchecki |

Na potrzeby Cloud Run obraz API budujemy jako `linux/amd64` (pre-flight w S5, wdrożenie w S6).

## Sprint 4 — lokalna weryfikacja kontenera API

Po przygotowaniu `docker/api.Dockerfile` można zbudować obraz poleceniem:

```bash
docker build -f docker/api.Dockerfile -t asi-api:s4 .
```

Następnie zespół uruchamia kontener z `PORT`, konfiguracją `API_KEY`, trybem `sql`
i **wolumenem na bazę SQLite**. Ścieżka wolumenu i zmienna `DATABASE_URL` muszą
odpowiadać zaimplementowanej konfiguracji. Do obrazu nie kopiujcie `.env`,
sekretów, pełnych danych ani lokalnych artefaktów nieprzeznaczonych do wdrożenia.

Sprawdźcie wspólnym smoke testem `/healthz`, `/predict`, zapis rekordu i brak
publicznego dostępu do `/predict` bez tokenu. Powtórzcie uruchomienie z limitem
`docker run --memory ...`. Konkretny limit dobierzcie do waszego modelu i zanotujcie
wynik. **Pełny trening i pobieranie W&B nie są częścią smoke testu API.**

Obraz musi umieć wczytać wybrany model ze Sprintu 3, dlatego wersje bibliotek
modelowych muszą być zgodne z pakietem modelu; sam `preflight-s4.txt` nie wystarczy.

## Jak uruchamiamy API u nas

1. Pobierz model production z W&B (raz, potrzebne `wandb login`):

   ```bash
   wandb artifact get s29759-asi-project/asi-projekt/churn-model:production --root data/06_models/production
   ```

2. Zbuduj obraz. Do obrazu nie trafia ani model, ani dane, ani `.env` (`.dockerignore`):

   ```bash
   docker build -f docker/api.Dockerfile -t asi-api:s4 .
   ```

3. W `.env` (kopia `.env.example`) ustaw `API_KEY` i `PERSISTENCE_MODE=sql`. Ścieżki w kontenerze
   podajemy przez `-e`, bo `.env.example` ma ścieżki do uruchamiania bez Dockera.
   Model podpinamy jako folder tylko do odczytu (ADR-3), baza leży na wolumenie `asi-state`:

   ```bash
   docker run -d --name asi-api --memory 512m -p 8000:8000 --env-file .env -e MODEL_PATH=/app/model -e DATABASE_URL=sqlite:////app/state/predictions.db -v "$(pwd)/data/06_models/production:/app/model:ro" -v asi-state:/app/state asi-api:s4
   ```

4. Smoke test. Token bierze z `.env`, rekordy liczy w kontenerze:

   ```bash
   python scripts/smoke_api.py --container asi-api --expect-persistence sql
   ```

Sprzątanie: `docker rm -f asi-api`. Baza zostaje, usuwa ją dopiero `docker volume rm asi-state`.

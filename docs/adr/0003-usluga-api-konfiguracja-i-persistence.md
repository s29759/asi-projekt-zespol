# ADR-3: Usługa API, konfiguracja i persistence (szkic s4)

- **Status:** proponowany
- **Sprint:** S4
- **Autor:** Łukasz de Sousa
- **Recenzent:** Alina Shevtsova

## Kontekst

W Sprincie 4 należało wystawić model produkcyjny jako usługę HTTP gotową do uruchomienia w kontenerze Docker. Główne ograniczenia to konfiguracja przez zmienne środowiskowe bez sekretów w repozytorium, podstawowa autoryzacja, logowanie predyckji oraz możliwość wyłącznia zapisu do bazy w testach i CI.

## Rozważone opcje

1. **Konfiguracja przez `os.getenv` oraz surowy SQL (`sqlite3`)**
   brak walidacji typów i wartości domyślnych przy starcie aplikacji oraz
  ręczne utrzymywanie zapytań SQL, co utrudnia zmianę silnika bazy danych
  w kolejnych sprintach.
2. **FastAPI + `pydantic-settings` + `X-API-Key` + SQLAlchemy 2.0 (`sql`/`disabled`)**
  - typowana konfiguracja ze zmiennych środowiskowych (szablon w `.env.example`),
  weryfikacja nagłówka `X-API-Key`, zapis przez `PredictionRepository` z 2 trybami
  persistence (`sql` oraz `disabled`) i 1 linią logu JSON na każdą predykcję
  bez sekretów.

## Decyzja

Proponujemy drugi wariant (`FastAPI` + `pydantic-settings` + `X-API-Key` +
`SQLAlchemy 2.0`). Zapewnia on typowaną konfigurację środowiska, łatwe
wyłączenie zapisu do SQLite w testach oraz bezpieczne logowanie predykcji
bez `API_KEY` i surowego `payload`. Model produkcyjny (`medium_60s`) pochodzi z wyników treningu ze Sprintu 3 i nie wrzucamy go na GitHuba.
Do kontenera Dockera trafia jako podpięty folder przy uruchomieniu (dzięki temu nie trzeba budować obrazu od nowa, jak zmieni się model).
Przy starcie API program sprawdza ścieżkę do pliku z modelem zapisaną w zmiennej `MODEL_PATH` i wczytuje go raz do pamięci, żeby nie ładować go z dysku przy każdym zapytaniu `/predict`.

| Wielkość | Wartość | Skąd pochodzi |
|---|---|---|
| Czas wykonania testów warstwy API (`pytest tests/api`) | 2,08 s (13 testów) | lokalne uruchomienie `pytest tests/api`|
| Rozmiar bazy SQLite w trybie `disabled` | 0 B (plik nie jest tworzony) | `tests/api/test_repository.py` / `repository.py`|
| Rozmiar obrazu Docker API | 1,23 GB (bez modelu, model podpinany folderem) | `docker images`|
| Pamięć kontenera z wczytanym modelem | działa z limitem 512 MB, smoke test przechodzi | `docker run --memory 512m`, `docker stats`|

## Odrzucone alternatywy

- **Bezpośrednie użycie `os.getenv` bez `pydantic-settings`:** odrzucone ze
  względu na brak automatycznej walidacji typów i wartości domyślnych przy
  starcie aplikacji.
- **Ręczne zapytania SQL (`sqlite3`) zamiast SQLAlchemy 2.0:** odrzucone,
  ponieważ utrudniałoby to zmianę silnika bazy danych w kolejnych sprintach.

## Konsekwencje

Po zaakceptowaniu decyzji konfiguracja i autoryzacja będą zarządzane wyłącznie
przez zmienne środowiskowe (`.env.example` w repozytorium, `*.db`
w `.gitignore`). W Sprincie 5 uzupełnimy dokument o stan i persistence
w lokalnym systemie wielousługowym, a w Sprincie 6 sfinalizujemy go
o zarządzanie sekretami, cloud persistence (np. GCP) i docelowy deployment.

## Historia

| Data | Zmiana |
|---|---|
| 2026-12-21 | utworzenie (szkic S4) |
| 2026-12-22 | rozmiar obrazu i test pamięci po dodaniu Dockerfile |

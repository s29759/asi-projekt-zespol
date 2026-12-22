# Pre-flight GCP na student credentials (checklista prowadzącej)

Status: **CZĘŚCIOWO WYKONANY** — podstawy sprawdzone (konto uczelniane, projekt, kredyty 50 USD, włączone API). Pozostałe kroki (deploy, sekrety, logi) do przetestowania przed Sprintem 6.
Kolumnę „Wynik” uzupełniamy dopiero po faktycznym sprawdzeniu. Nie wpisujemy wyników
przewidywanych ani zakładanych.

## Cel

Sprawdzić, czy na uprawnieniach student credentials da się wykonać wszystko, czego wymagają
Sprinty 4–6: Artifact Registry, Cloud Run, Secret Manager, Cloud Logging. Wynik musi być znany
**przed pre-flightem GCP zespołów w Sprincie 4** (start sprintu 26.11.2026).

Jeżeli któraś usługa wymagana w CORE okaże się niedostępna, jest to konkretny błąd planu —
decyzja o zamienniku zapada przed Sprintem 4.

## Przebieg

Test wykonujemy na koncie z takimi samymi uprawnieniami jak konta studentów, w nowym projekcie
testowym, w regionie wybranym dla kursu. Polecenia są przykładowe — zapisujemy faktycznie
użyte warianty.

| # | Sprawdzenie | Przykładowe polecenie / sposób | Oczekiwany wynik | Wynik (do uzupełnienia) | Uwagi |
|---|---|---|---|---|---|
| 1 | Logowanie i konfiguracja CLI | `gcloud auth login`, `gcloud config list` | konto aktywne | OK | zalogowano na konto uczelniane (`@pjwstk.edu.pl`) |
| 2 | Utworzenie projektu | konsola albo `gcloud projects create <id>` | projekt istnieje | OK | utworzono w konsoli GCP, Project ID: `asi-projekt-zespol` |
| 3 | Billing / kredyty | konsola Billing: konto rozliczeniowe przypięte do projektu | kredyty widoczne | OK | kredyty 50 USD aktywne, konto rozliczeniowe przypięte |
| 4 | Włączenie API | `gcloud services enable run.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com logging.googleapis.com` | API włączone | OK | włączone: `run`, `artifactregistry`, `secretmanager`, `logging` |
| 5 | Uprawnienia IAM w projekcie | `gcloud projects get-iam-policy <id>` | znana lista ról studenta | nie testowano | do sprawdzenia przed Sprintem 6 |
| 6 | Dodanie prowadzącej jako Viewer (warunkowe, nie jest DoD) | `gcloud projects add-iam-policy-binding <id> --member=user:<email> --role=roles/viewer` | operacja dozwolona albo nie | nie testowano | brak uprawnień nie wpływa na zaliczenie |
| 7 | Repozytorium Artifact Registry | `gcloud artifacts repositories create <repo> --repository-format=docker --location=<region>` | repozytorium istnieje | OK | utworzono repo `asi` (docker, `europe-central2`) |
| 8 | Push obrazu `linux/amd64` | `gcloud auth configure-docker <region>-docker.pkg.dev`, `docker buildx build --platform=linux/amd64 ... --push` | obraz w rejestrze | nie testowano | do sprawdzenia przed Sprintem 6 |
| 9 | Publiczny deploy Cloud Run | `gcloud run deploy hello --image=us-docker.pkg.dev/cloudrun/container/hello --region=<region> --allow-unauthenticated` | URL odpowiada | nie testowano | polityki organizacji mogą blokować dostęp publiczny |
| 10 | Ustawienia usługi | `--memory`, `--timeout`, `--min-instances=0`, `--session-affinity` | ustawienia przyjęte | nie testowano | wymagane dla UI w Streamlit |
| 11 | Sekret w Secret Manager | `gcloud secrets create asi-api-key --data-file=-` | sekret istnieje | nie testowano | do sprawdzenia przed Sprintem 6 |
| 12 | Dostęp usługi do sekretu | nadanie roli Secret Manager Secret Accessor kontu usługi Cloud Run i deploy z `--set-secrets=API_KEY=asi-api-key:1` | usługa widzi wartość jako zmienną środowiskową | nie testowano | do sprawdzenia przed Sprintem 6 |
| 13 | Odczyt logów | `gcloud logging read 'resource.type="cloud_run_revision"' --limit=10` | logi usługi widoczne | nie testowano | do sprawdzenia przed Sprintem 6 |
| 14 | Kontrola kosztów | konsola Billing: budżet i alert | budżet ustawiony albo informacja o braku uprawnień | nie testowano | do sprawdzenia przed Sprintem 6 |
| 15 | Sprzątanie | usunięcie usługi, obrazów, sekretu i projektu testowego | brak zasobów | nie testowano | do sprawdzenia po testach |

## Decyzje po pre-flighcie

| Obszar | Wynik | Konsekwencja dla Sprintów 4–6 |
|---|---|---|
| Artifact Registry | OK | repozytorium `asi` utworzone w `europe-central2`, gotowe pod push obrazu |
| Cloud Run (w tym dostęp publiczny) | API włączone | gotowe do testu deployu w kolejnych krokach |
| Secret Manager | API włączone | gotowe do testu sekretów w kolejnych krokach |
| Cloud Logging | API włączone | gotowe do testu odczytu logów w kolejnych krokach |
| IAM / Viewer dla prowadzącej | nie testowano | wyłącznie warunkowo; nie jest DoD |
| Billing / kredyty | OK | 50 USD aktywne, konto rozliczeniowe przypięte do projektu |

Data wykonania: 2026-12-22 · Wykonał: Łukasz de Sousa

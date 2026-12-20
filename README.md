# Testowanie i Jakość Oprogramowania

## Autor
Kamil

## Temat projektu
Aplikacja do zarządzania bilansem kalorycznym i planowania diety.

## Opis projektu
Aplikacja webowa (REST API + interfejs użytkownika), która pozwala:
- uzupełnić profil (płeć, wiek, waga, wzrost, aktywność, cel) i obliczyć BMR (wzór Mifflina-St Jeora), TDEE oraz dzienny limit kalorii i makroskładników,
- zarządzać bazą produktów spożywczych (dodawanie, wyszukiwanie, usuwanie),
- prowadzić dziennik posiłków (śniadanie, obiad, kolacja, przekąska) dla wybranej daty,
- śledzić bilans dnia na dashboardzie (paski postępu, pozostałe kalorie, ostrzeżenie o przekroczeniu limitu).

Architektura warstwowa: `routers` → `services` → `repositories` → `models`, walidacja w `schemas`. Zastosowane wzorce: **Repository**, **Strategy** (cele dietetyczne), **Dependency Injection** (FastAPI `Depends`).

## Uruchomienie projektu

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

- Interfejs użytkownika: http://127.0.0.1:8000/
- Swagger UI: http://127.0.0.1:8000/docs

Baza SQLite (`calorie_app.db`) tworzy się automatycznie i jest zasilana przykładowymi produktami.

## Testy

Uruchomienie wszystkich testów:

```powershell
pytest
```

Testy napisane są według konwencji **AAA (Arrange-Act-Assert)**.

### Testy jednostkowe (22) – [`tests/unit`](tests/unit)
- [`test_nutrition_calculator.py`](tests/unit/test_nutrition_calculator.py) – BMR dla kobiet i mężczyzn, TDEE dla poziomów aktywności, podział makroskładników, przeliczanie wartości dla gramatury, walidacja błędnych danych.
- [`test_goal_strategy.py`](tests/unit/test_goal_strategy.py) – wybór strategii dla celu, deficyt/nadwyżka kaloryczna, rozkład białka.
- [`test_services.py`](tests/unit/test_services.py) – serwisy z repozytoriami zastąpionymi mockami: 404 dla brakującego produktu, odrzucenie duplikatu, obliczanie celów profilu, wykrywanie przekroczenia limitu.

### Testy integracyjne (15) – [`tests/integration`](tests/integration)
- [`test_api.py`](tests/integration/test_api.py) – testy endpointów HTTP przez `TestClient` na bazie SQLite w pamięci (konfiguracja w [`conftest.py`](tests/integration/conftest.py)): CRUD produktów, wyszukiwanie, profil i cele, dziennik posiłków, podsumowanie dnia oraz kody błędów 400/404/422.

## Dokumentacja API

| Metoda | Endpoint | Opis | Kody odpowiedzi |
|---|---|---|---|
| GET | `/api/products?search=` | Lista produktów (opcjonalne wyszukiwanie po nazwie) | 200 |
| POST | `/api/products` | Dodanie produktu | 201, 400 (duplikat), 422 |
| DELETE | `/api/products/{product_id}` | Usunięcie produktu | 204, 404 |
| GET | `/api/profile` | Pobranie profilu | 200, 404 |
| PUT | `/api/profile` | Zapis/aktualizacja profilu | 200, 422 |
| GET | `/api/profile/targets` | BMR, TDEE, limit kcal, makroskładniki | 200, 404 |
| GET | `/api/meal-entries?entry_date=YYYY-MM-DD` | Podsumowanie dnia z wpisami | 200 |
| POST | `/api/meal-entries` | Dodanie wpisu do dziennika | 201, 404, 422 |
| PATCH | `/api/meal-entries/{entry_id}` | Edycja wpisu | 200, 404, 422 |
| DELETE | `/api/meal-entries/{entry_id}` | Usunięcie wpisu | 204, 404 |

Przykład – `POST /api/meal-entries`:
```json
{ "entry_date": "2026-12-20", "category": "breakfast", "product_id": 4, "grams": 80 }
```

Pełna interaktywna dokumentacja: `/docs`.

## Przypadki testowe dla testera manualnego (TestCase)

| ID | Tytuł | Warunki początkowe | Kroki testowe | Oczekiwany rezultat |
|---|---|---|---|---|
| TC001 | Zapis profilu i obliczenie celów | Aplikacja uruchomiona, zakładka **Profil** | 1. Wybierz płeć „Mężczyzna”. 2. Wpisz wiek 30, wagę 80, wzrost 180. 3. Wybierz aktywność „Umiarkowany” i cel „Redukcja”. 4. Kliknij **Zapisz profil**. | Komunikat „Profil zapisany”; wyświetla się BMR 1780 kcal, TDEE 2759 kcal, cel dzienny 2207 kcal. |
| TC002 | Walidacja ujemnej wagi | Zakładka **Profil** | 1. Wpisz wagę -70. 2. Uzupełnij pozostałe pola. 3. Kliknij **Zapisz profil**. | Profil nie zostaje zapisany, wyświetla się komunikat o błędnej wartości. |
| TC003 | Zmiana celu na „Masa” | Zapisany profil z TC001 | 1. Zmień cel na „Masa”. 2. Kliknij **Zapisz profil**. | Cel dzienny rośnie do ok. 3173 kcal (TDEE + 15%). |
| TC004 | Wyświetlenie bazy produktów | Zakładka **Produkty** | 1. Otwórz zakładkę **Produkty**. | Tabela zawiera kilkanaście przykładowych produktów z kcal i makroskładnikami. |
| TC005 | Wyszukiwanie produktu | Zakładka **Produkty** | 1. Wpisz „ban” w pole **Szukaj**. | W tabeli widoczny jest tylko produkt „Banana”. |
| TC006 | Dodanie nowego produktu | Zakładka **Produkty** | 1. Wpisz nazwę „Twaróg”, kcal 98, białko 11, węglowodany 3.4, tłuszcze 4.3. 2. Kliknij **Dodaj**. | Komunikat „Produkt dodany”; „Twaróg” pojawia się w tabeli. |
| TC007 | Dodanie produktu o istniejącej nazwie | Produkt „Banana” istnieje | 1. Wpisz nazwę „Banana” i dowolne wartości. 2. Kliknij **Dodaj**. | Wyświetla się błąd informujący, że produkt o tej nazwie już istnieje. |
| TC008 | Dodanie posiłku do dziennika | Zakładka **Dziennik**, dzisiejsza data | 1. Wybierz posiłek „Śniadanie”. 2. Wybierz produkt „Oatmeal (dry)”. 3. Wpisz gramaturę 80. 4. Kliknij **Dodaj wpis**. | Wpis pojawia się w sekcji „Śniadanie” z wartością 303.2 kcal. |
| TC009 | Usunięcie wpisu z dziennika | Istnieje wpis z TC008 | 1. Kliknij **Usuń** przy wpisie. | Wpis znika z dziennika, a dashboard nie uwzględnia już jego kalorii. |
| TC010 | Ostrzeżenie o przekroczeniu limitu | Zapisany profil z TC001 | 1. W **Dzienniku** dodaj „Olive oil” 300 g jako „Kolacja”. 2. Przejdź do **Dashboard**. | Czerwony komunikat „Przekroczono dzienny limit kalorii o 445 kcal!”, pasek kalorii jest czerwony. |
| TC011 | Dashboard bez profilu | Brak zapisanego profilu (pusta baza) | 1. Otwórz zakładkę **Dashboard**. | Komunikat „Ustaw profil, aby zobaczyć cele i bilans.” |
| TC012 | Walidacja zerowej gramatury | Zakładka **Dziennik** | 1. Wybierz produkt. 2. Wpisz gramaturę 0. 3. Kliknij **Dodaj wpis**. | Wpis nie zostaje dodany, wyświetla się komunikat o błędnej wartości. |

## Technologie użyte w projekcie
- Python 3.11, FastAPI, Pydantic, SQLAlchemy, SQLite, Uvicorn
- HTML5, CSS3, Vanilla JavaScript (Fetch API)
- pytest, httpx (`fastapi.testclient`)

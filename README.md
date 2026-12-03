# System magazynowy – projekt bazodanowy

Relacyjna baza danych (SQLite) do zarządzania stanami magazynowymi, lokalizacjami, kontrahentami i historią ruchów towarowych (`PZ`, `WZ`, `MM`).

## Struktura projektu

- `dbdiagram.io_schema` – schemat ERD w formacie DBML (do podglądu na [dbdiagram.io](https://dbdiagram.io)).
- `sql/schema.sql` – skrypt tworzący 5 tabel bazy danych wraz z kluczami głównymi i obcymi (relacjami).
- `sql/demo_queries.sql` – proste zapytania `SELECT` pokazujące dane i relacje między tabelami.
- `data_generator/` – generator spójnych danych testowych (`output/seed.sql`), skrypt ładujący do SQLite (`load_sqlite.py`) oraz testy spójności (`verify.sql`).

## Tabele i relacje

- `products` – kartoteka produktów (unikalny kod `sku`, nazwa, jednostka, waga, próg alarmowy `min_stock`).
- `locations` – fizyczne miejsca składowania w magazynie (unikalny `code`, strefa, udźwig `max_weight_kg`).
- `contractors` – dostawcy i odbiorcy (`SUPPLIER`, `CLIENT`, `BOTH`).
- `stock_levels` – tabela łącząca **N:M** (`products` ↔ `locations`) z aktualnym stanem ilościowym.
- `stock_movements` – historia operacji magazynowych (`PZ` – przyjęcie, `WZ` – wydanie, `MM` – przesunięcie wewnętrzne), powiązana z `products`, `contractors` oraz `locations` (źródłową i docelową).

## Uruchomienie krok po kroku

### 1. Utworzenie bazy, załadowanie danych i sprawdzenie spójności

```bash
python data_generator/load_sqlite.py magazyn.db --schema sql/schema.sql
```

(Plik `magazyn.db` jest ignorowany przez git – przed ponownym utworzeniem od zera wystarczy go usunąć.)

### 2. Uruchomienie przykładowych zapytań `SELECT`

```bash
sqlite3 -box magazyn.db ".read sql/demo_queries.sql"
```

### Alternatywnie – samo `sqlite3` (bez Pythona)

```bash
sqlite3 magazyn.db ".read sql/schema.sql"
sqlite3 magazyn.db ".read data_generator/output/seed.sql"
sqlite3 -box magazyn.db ".read data_generator/verify.sql"
sqlite3 -box magazyn.db ".read sql/demo_queries.sql"
```

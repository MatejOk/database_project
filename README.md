# System magazynowy – projekt bazodanowy

Relacyjna baza danych (PostgreSQL) do zarządzania stanami magazynowymi, lokalizacjami, kontrahentami i historią ruchów towarowych (`PZ`, `WZ`, `MM`).

## Struktura projektu

- `dbdiagram.io_schema` – schemat ERD w formacie DBML (do podglądu na [dbdiagram.io](https://dbdiagram.io)).
- `sql/schema.sql` – skrypt tworzący 5 tabel bazy danych wraz z kluczami głównymi i obcymi (relacjami).
- `sql/functions_triggers_roles.sql` – funkcje, wyzwalacze i role.
- `sql/demo_queries.sql` – proste zapytania `SELECT` pokazujące dane i relacje między tabelami.
- `data_generator/` – generator spójnych danych testowych (`output/seed.sql`), testy spójności (`verify.sql`) oraz wygenerowana dokumentacja HTML (`docs/`).

## Tabele i relacje

- `products` – kartoteka produktów (unikalny kod `sku`, nazwa, jednostka, waga, próg alarmowy `min_stock`).
- `locations` – fizyczne miejsca składowania w magazynie (unikalny `code`, strefa, udźwig `max_weight_kg`).
- `contractors` – dostawcy i odbiorcy (`SUPPLIER`, `CLIENT`, `BOTH`).
- `stock_levels` – tabela łącząca **N:M** (`products` ↔ `locations`) z aktualnym stanem ilościowym. Wypełnia ją wyzwalacz przy każdym ruchu magazynowym.
- `stock_movements` – historia operacji magazynowych (`PZ` – przyjęcie, `WZ` – wydanie, `MM` – przesunięcie wewnętrzne), powiązana z `products`, `contractors` oraz `locations` (źródłową i docelową).

## Funkcje, wyzwalacze i role

| rodzaj    | nazwa                                   | zadanie                                                                                          |
| --------- | --------------------------------------- | ------------------------------------------------------------------------------------------------ |
| funkcja   | `product_stock(product_id)`             | łączny stan produktu na wszystkich lokalizacjach                                                 |
| funkcja   | `free_capacity_kg(location_id)`         | ile kilogramów zmieści się jeszcze na lokalizacji                                                |
| funkcja   | `products_below_minimum()`              | tabela produktów, których stan spadł poniżej `min_stock`                                         |
| wyzwalacz | `products_set_updated_at`               | przy edycji produktu sam ustawia `updated_at`                                                    |
| wyzwalacz | `stock_movements_check_contractor_type` | blokuje PZ od klienta i WZ do dostawcy                                                           |
| wyzwalacz | `stock_movements_update_stock_levels`   | po każdym ruchu zmienia `stock_levels`, a blokuje wydanie ponad stan i przekroczenie udźwigu     |
| rola      | `administrator`                         | pełny dostęp do wszystkich tabel                                                                 |
| rola      | `warehouse_worker`                      | widzi towar i lokalizacje, rejestruje ruchy, a z danych kontrahentów widzi tylko nazwę i typ     |
| rola      | `analyst`                               | czyta wszystkie tabele i niczego nie zmienia                                                     |

## Uruchomienie krok po kroku

Potrzebny jest PostgreSQL 14 lub nowszy z klientem `psql`. Polecenia trzeba uruchamiać jako superużytkownik PostgreSQL, bo tworzenie ról wymaga takich uprawnień.

### 1. Utworzenie bazy, załadowanie danych i sprawdzenie spójności

```bash
createdb magazyn
psql -d magazyn -v ON_ERROR_STOP=1 -f sql/schema.sql
psql -d magazyn -v ON_ERROR_STOP=1 -f sql/functions_triggers_roles.sql
psql -d magazyn -v ON_ERROR_STOP=1 -f data_generator/output/seed.sql
psql -d magazyn -f data_generator/verify.sql
```

Kolejność ma znaczenie: wyzwalacze muszą istnieć przed załadowaniem `seed.sql`, bo to one wypełniają tabelę `stock_levels`. `verify.sql` zwraca listę reguł z liczbą naruszeń. Przy poprawnych danych każda liczba wynosi `0`.

Żeby utworzyć bazę od zera, wystarczy powtórzyć te polecenia bez `createdb`, bo `schema.sql` zaczyna od usunięcia tabel.

### 2. Uruchomienie przykładowych zapytań `SELECT`

```bash
psql -d magazyn -f sql/demo_queries.sql
```

### 3. Sprawdzenie ról

Role nie mają hasła ani prawa logowania. Najprościej przełączyć się na nie w `psql -d magazyn`:

```sql
SET ROLE warehouse_worker;
SELECT * FROM products_below_minimum();
SELECT email FROM contractors;
RESET ROLE;
```

Drugie zapytanie kończy się błędem `permission denied`, bo magazynier nie widzi e-maili kontrahentów.

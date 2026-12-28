# Generator danych testowych

Generuje spójne dane dla tabel `products`, `locations`, `contractors` i `stock_movements`.
Tabelę `stock_levels` wypełnia w bazie wyzwalacz z pliku `../sql/functions_triggers_roles.sql` podczas ładowania ruchów.
Ten sam `--seed` zawsze daje identyczne dane, o ile zainstalowane są wersje bibliotek z `requirements.txt`.

## Instalacja

```bash
pip install -r requirements.txt
```

## Generowanie

```bash
python main.py
```

Wynik trafia do `output/seed.sql`. Parametry (`python main.py --help` pokazuje je wszystkie):

| parametr         | domyślnie         | znaczenie                                 |
| ---------------- | ----------------- | ----------------------------------------- |
| `--seed`         | `42`              | ziarno losowania                          |
| `--start`        | `2026-01-02`      | pierwszy dzień ruchów                     |
| `--end`          | `2026-11-25`      | ostatni dzień ruchów                      |
| `--contractors`  | `40`              | liczba kontrahentów                       |
| `--docs-per-day` | `6`               | średnia liczba dokumentów w dniu roboczym |
| `--output`       | `output/seed.sql` | plik wynikowy                             |

## Ładowanie do PostgreSQL i kontrola spójności

```bash
createdb magazyn
psql -d magazyn -v ON_ERROR_STOP=1 -f ../sql/schema.sql
psql -d magazyn -v ON_ERROR_STOP=1 -f ../sql/functions_triggers_roles.sql
psql -d magazyn -v ON_ERROR_STOP=1 -f output/seed.sql
psql -d magazyn -f verify.sql
```

`verify.sql` zwraca 14 reguł z liczbą naruszeń. Przy poprawnych danych każda liczba wynosi `0`.

## Skrypty

| plik                               | zadanie                                                                        |
| ---------------------------------- | ------------------------------------------------------------------------------ |
| `main.py`                          | wczytuje parametry, uruchamia generatory po kolei i zapisuje `output/seed.sql` |
| `generate_products_data.py`        | katalog 40 produktów i daty ich utworzenia                                     |
| `generate_locations_data.py`       | lokalizacje w trzech strefach i wybór strefy dla produktu                      |
| `generate_contractors_data.py`     | dostawcy, klienci i osoby prywatne z biblioteki Faker                          |
| `generate_stock_movements_data.py` | symulacja dni roboczych, która tworzy dokumenty PZ, WZ i MM                    |
| `verify.sql`                       | zapytania sprawdzające spójność danych w bazie                                 |

Jak przygotować środowisko:

```bash
cd ~/Downloads/studia/semestr3/bazyDanych/projekt/database_project/data_generator

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pdoc
```

Jak wygenerować dokumentację:

```bash
cd ~/Downloads/studia/semestr3/bazyDanych/projekt/database_project/data_generator
source .venv/bin/activate
pdoc --docformat google -t docs_template -o docs ./main.py ./generate_*.py
```

Opis na stronie głównej dokumentacji znajduje się w pliku `docs_template/index.html.jinja2`.

Jak odpalić dokumentację lokalnie:

Wystarczy otworzyć plik `docs/index.html`.

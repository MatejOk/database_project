"""Punkt startowy generatora danych testowych.

Uruchamia generatory kolejnych tabel w kolejności zgodnej z kluczami obcymi
i zapisuje wynik jako skrypt SQL z poleceniami ``INSERT``::

    python main.py
    python main.py --seed 7 --docs-per-day 10 --output output/seed.sql

Tabeli ``stock_levels`` generator nie wypełnia. Stany liczy w bazie wyzwalacz
``update_stock_levels`` z pliku ``sql/functions_triggers_roles.sql`` podczas
wstawiania ruchów, dlatego ten plik trzeba załadować przed ``seed.sql``.
"""

import argparse
from dataclasses import asdict
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from random import Random

from generate_contractors_data import MIN_CONTRACTORS, generate_contractors_data
from generate_locations_data import generate_locations_data
from generate_products_data import MIN_PERIOD_DAYS, generate_products_data
from generate_stock_movements_data import MAX_DOCS_PER_DAY, MIN_DOCS_PER_DAY, generate_stock_movements_data


def parse_args() -> argparse.Namespace:
    """Wczytuje i sprawdza parametry podane w linii poleceń.

    Okres musi mieć co najmniej ``generate_products_data.MIN_PERIOD_DAYS`` dni,
    kontrahentów musi być co najmniej ``generate_contractors_data.MIN_CONTRACTORS``,
    a średnia liczba dokumentów dziennie musi mieścić się między
    ``generate_stock_movements_data.MIN_DOCS_PER_DAY`` a ``generate_stock_movements_data.MAX_DOCS_PER_DAY``.

    Returns:
        Parametry: ``seed``, ``start``, ``end``, ``contractors``, ``docs_per_day`` i ``output``.
    """
    parser = argparse.ArgumentParser(description="Generator spójnych danych testowych dla bazy magazynowej.")
    parser.add_argument("--seed", type=int, default=42, help="ziarno losowania; ten sam seed daje te same dane")
    parser.add_argument("--start", type=date.fromisoformat, default=date(2026, 1, 2), help="pierwszy dzień ruchów")
    parser.add_argument("--end", type=date.fromisoformat, default=date(2026, 11, 25), help="ostatni dzień ruchów")
    parser.add_argument("--contractors", type=int, default=40, help="liczba kontrahentów")
    parser.add_argument(
        "--docs-per-day",
        type=float,
        default=6,
        help=f"średnia liczba dokumentów dziennie, od {MIN_DOCS_PER_DAY} do {MAX_DOCS_PER_DAY}",
    )
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "output" / "seed.sql")
    args = parser.parse_args()

    if (args.end - args.start).days < MIN_PERIOD_DAYS:
        parser.error(f"okres musi mieć co najmniej {MIN_PERIOD_DAYS} dni")
    if args.contractors < MIN_CONTRACTORS:
        parser.error(f"--contractors musi wynosić co najmniej {MIN_CONTRACTORS}")
    if not MIN_DOCS_PER_DAY <= args.docs_per_day <= MAX_DOCS_PER_DAY:
        parser.error(f"--docs-per-day musi wynosić od {MIN_DOCS_PER_DAY} do {MAX_DOCS_PER_DAY}")

    return args


def to_sql(value: object) -> str:
    """Zamienia wartość z Pythona na literał SQL.

    Args:
        value: ``None``, ``bool``, liczba, data z godziną albo tekst.

    Returns:
        Literał SQL, np. ``NULL``, ``TRUE``, ``12.50`` albo ``'Kabel HDMI'``.
    """
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, (int, Decimal)):
        return str(value)
    if isinstance(value, datetime):
        return f"'{value:%Y-%m-%d %H:%M:%S}'"

    return "'" + str(value).replace("'", "''") + "'"


def insert_statement(table: str, row: object) -> str:
    """Buduje polecenie ``INSERT`` dla jednego wiersza.

    Nazwy kolumn pochodzą z pól klasy wiersza, np. ``Product`` albo ``Location``.

    Args:
        table: Nazwa tabeli.
        row: Obiekt dataclass reprezentujący wiersz.

    Returns:
        Jedno polecenie ``INSERT INTO ... VALUES (...);``.
    """
    values = asdict(row)
    columns = ", ".join(values)
    literals = ", ".join(to_sql(value) for value in values.values())

    return f"INSERT INTO {table} ({columns}) VALUES ({literals});"


def write_sql(path: Path, tables: dict[str, list]) -> None:
    """Zapisuje wszystkie tabele do jednego pliku SQL objętego transakcją.

    Wiersze mają jawne identyfikatory, dlatego na końcu pliku licznik ``IDENTITY``
    każdej tabeli przestawiany jest za ostatni użyty ``id``. Dzięki temu kolejny
    ``INSERT`` bez podanego ``id`` nie trafi na istniejący klucz.

    Args:
        path: Ścieżka pliku wynikowego.
        tables: Słownik ``{nazwa tabeli: lista wierszy}`` w kolejności wstawiania.
    """
    lines = ["BEGIN;"]

    for table, rows in tables.items():
        lines += [insert_statement(table, row) for row in rows]

    for table, rows in tables.items():
        next_id = max(row.id for row in rows) + 1
        lines.append(f"ALTER TABLE {table} ALTER COLUMN id RESTART WITH {next_id};")

    lines.append("COMMIT;")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    """Generuje dane tabel i zapisuje je do pliku SQL."""
    args = parse_args()
    rng = Random(args.seed)

    products = generate_products_data(rng, args.start, args.end)
    locations = generate_locations_data(rng)
    contractors = generate_contractors_data(rng, args.contractors)
    stock_movements = generate_stock_movements_data(
        rng, products, locations, contractors, args.start, args.end, args.docs_per_day
    )

    tables = {
        "products": products,
        "locations": locations,
        "contractors": contractors,
        "stock_movements": stock_movements,
    }
    write_sql(args.output, tables)

    print(f"Zapisano {args.output}")
    for table, rows in tables.items():
        print(f"  {table:<16} {len(rows):>6} wierszy")


if __name__ == "__main__":
    main()

"""Generowanie lokalizacji magazynowych (tabela ``locations``).

Strefy magazynu opisuje ``ZONES``. Każda strefa składa się z regałów, a każdy
regał z poziomów. Kod lokalizacji ``A-01-03`` oznacza strefę A, regał 1, poziom 3.
"""

from dataclasses import dataclass
from decimal import Decimal
from random import Random

from generate_products_data import Product

INACTIVE_LOCATION_SHARE = 0.05
"""Udział lokalizacji nieaktywnych, które nie biorą udziału w ruchach."""

HEAVY_PRODUCT_KG = Decimal("3")
"""Produkt o takiej lub większej wadze jednostki trafia do strefy A."""


@dataclass
class Zone:
    """Układ jednej strefy magazynu."""

    name: str
    """Nazwa strefy zapisywana w kolumnie ``zone``."""

    letter: str
    """Litera strefy używana w kodzie lokalizacji."""

    racks: int
    """Liczba regałów w strefie."""

    levels: int
    """Liczba poziomów w każdym regale."""

    max_weight_kg: Decimal
    """Nośność jednej lokalizacji w kilogramach."""


ZONES = [
    Zone("Strefa A", "A", racks=6, levels=4, max_weight_kg=Decimal("1000")),
    Zone("Strefa B", "B", racks=10, levels=5, max_weight_kg=Decimal("200")),
    Zone("Strefa C", "C", racks=4, levels=3, max_weight_kg=Decimal("800")),
]
"""Strefy magazynu. Każda daje ``racks × levels`` lokalizacji."""


@dataclass
class Location:
    """Jeden wiersz tabeli ``locations``."""

    id: int
    """Identyfikator lokalizacji."""

    code: str
    """Unikalny kod miejsca, np. ``A-01-03``."""

    zone: str
    """Nazwa strefy magazynu."""

    max_weight_kg: Decimal
    """Maksymalna waga towaru na lokalizacji."""

    is_active: bool
    """Czy lokalizacja może być używana."""


def zone_for(product: Product) -> str:
    """Zwraca strefę, w której składuje się dany produkt.

    Kable sprzedawane na metry trafiają do strefy C, produkty o wadze jednostki
    co najmniej ``HEAVY_PRODUCT_KG`` do strefy A, a cała reszta do strefy B.

    Args:
        product: Produkt, dla którego szukamy strefy.

    Returns:
        Nazwa strefy, np. ``Strefa A``.
    """
    if product.unit == "m":
        return "Strefa C"

    if product.unit_weight_kg >= HEAVY_PRODUCT_KG:
        return "Strefa A"

    return "Strefa B"


def generate_locations_data(rng: Random) -> list[Location]:
    """Tworzy lokalizacje dla wszystkich regałów i poziomów z ``ZONES``.

    Część lokalizacji, określona przez ``INACTIVE_LOCATION_SHARE``, jest nieaktywna.

    Args:
        rng: Generator liczb losowych współdzielony przez wszystkie skrypty.

    Returns:
        Lista lokalizacji z identyfikatorami od 1.
    """
    locations = []

    for zone in ZONES:
        for rack in range(1, zone.racks + 1):
            for level in range(1, zone.levels + 1):
                locations.append(Location(
                    id=len(locations) + 1,
                    code=f"{zone.letter}-{rack:02}-{level:02}",
                    zone=zone.name,
                    max_weight_kg=zone.max_weight_kg,
                    is_active=rng.random() >= INACTIVE_LOCATION_SHARE,
                ))

    return locations

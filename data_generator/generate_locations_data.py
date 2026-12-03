"""Generowanie lokalizacji magazynowych (tabela ``locations``).

Magazyn ma trzy strefy. Każda strefa składa się z regałów, a każdy regał
z poziomów. Kod lokalizacji ``A-01-03`` oznacza strefę A, regał 1, poziom 3.
"""

from dataclasses import dataclass
from decimal import Decimal
from random import Random

from generate_products_data import Product

INACTIVE_LOCATION_SHARE = 0.05
HEAVY_PRODUCT_KG = Decimal("3")


@dataclass
class Zone:
    """Układ jednej strefy magazynu.

    Attributes:
        name: Nazwa strefy zapisywana w kolumnie ``zone``.
        letter: Litera strefy używana w kodzie lokalizacji.
        racks: Liczba regałów w strefie.
        levels: Liczba poziomów w każdym regale.
        max_weight_kg: Nośność jednej lokalizacji w kilogramach.
    """

    name: str
    letter: str
    racks: int
    levels: int
    max_weight_kg: Decimal


ZONES = [
    Zone("Strefa A", "A", racks=6, levels=4, max_weight_kg=Decimal("1000")),
    Zone("Strefa B", "B", racks=10, levels=5, max_weight_kg=Decimal("200")),
    Zone("Strefa C", "C", racks=4, levels=3, max_weight_kg=Decimal("800")),
]


@dataclass
class Location:
    """Jeden wiersz tabeli ``locations``.

    Attributes:
        id: Identyfikator lokalizacji.
        code: Unikalny kod miejsca, np. ``A-01-03``.
        zone: Nazwa strefy magazynu.
        max_weight_kg: Maksymalna waga towaru na lokalizacji.
        is_active: Czy lokalizacja może być używana.
    """

    id: int
    code: str
    zone: str
    max_weight_kg: Decimal
    is_active: bool


def zone_for(product: Product) -> str:
    """Zwraca strefę, w której składuje się dany produkt.

    Kable sprzedawane na metry trafiają do strefy C, ciężki towar
    (od 3 kg za sztukę) do strefy A, a cała reszta do strefy B.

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

    Około 5% lokalizacji jest nieaktywnych i nie bierze udziału w ruchach.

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

"""Generowanie stanów magazynowych (tabela ``stock_levels``).

Stany nie są losowane. Powstają z sumowania ruchów magazynowych, dlatego
zawsze zgadzają się z historią w tabeli ``stock_movements``.
"""

from dataclasses import dataclass
from datetime import datetime

from generate_stock_movements_data import StockMovement


@dataclass
class StockLevel:
    """Jeden wiersz tabeli ``stock_levels``.

    Attributes:
        product_id: Produkt leżący na lokalizacji.
        location_id: Lokalizacja, na której leży produkt.
        quantity: Aktualna ilość, zawsze dodatnia.
        updated_at: Moment ostatniego ruchu tej pary produkt–lokalizacja.
    """

    product_id: int
    location_id: int
    quantity: int
    updated_at: datetime


def generate_stock_levels_data(stock_movements: list[StockMovement]) -> list[StockLevel]:
    """Liczy aktualny stan każdej pary produkt–lokalizacja na podstawie ruchów.

    Ruch zmniejsza stan na ``from_location_id`` i zwiększa na ``to_location_id``.
    Pary, na których nic już nie leży, są pomijane.

    Args:
        stock_movements: Wynik ``generate_stock_movements_data`` w kolejności chronologicznej.

    Returns:
        Stany posortowane po produkcie i lokalizacji.
    """
    quantities: dict[tuple[int, int], int] = {}
    last_changes: dict[tuple[int, int], datetime] = {}

    for movement in stock_movements:
        changes = [(movement.from_location_id, -movement.quantity), (movement.to_location_id, movement.quantity)]

        for location_id, delta in changes:
            if location_id is not None:
                key = (movement.product_id, location_id)
                quantities[key] = quantities.get(key, 0) + delta
                last_changes[key] = movement.created_at

    return [
        StockLevel(product_id, location_id, quantity, last_changes[(product_id, location_id)])
        for (product_id, location_id), quantity in sorted(quantities.items())
        if quantity > 0
    ]
